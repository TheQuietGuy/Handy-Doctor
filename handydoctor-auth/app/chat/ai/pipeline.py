"""
app/chat/ai/pipeline.py — RAG pipeline orchestrator.

Flow
────
User query
  ↓
1. Emergency pre-check (triage.classify_query)
   → if red: return canned emergency response immediately (no LLM call)

2. Retrieval  (retriever.retrieve)
   → top-k relevant NHS/WHO/NICE guideline chunks

3. Prompt construction
   → system prompt (role + safety disclaimer)
   → context block (retrieved chunks)
   → conversation history (last N turns)
   → user message

4. Generation (OpenAI if key set, otherwise the guidance library text itself)
   → with no matching chunk, neither runs: the rules decide and we round up

5. Triage classification (triage.classify_response)
   → derive severity badge from generated content

6. Return AIResponse
   → content, severity, citations, is_emergency flag

Config
──────
Set OPENAI_API_KEY in .env to enable real generation.
Set OPENAI_MODEL   to override (default: gpt-4o-mini for cost efficiency).
Leave key unset → library answers (deterministic, no external calls).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from app.chat.ai import care
from app.chat.ai.redflags import evaluate as evaluate_red_flags
from app.chat.ai.redflags import infer_age
from app.chat.ai.retrieval import BaseRetriever, Chunk, MockRetriever
from app.chat.ai.triage import classify_query, classify_response

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """\
You are HandyDoctor, a medical triage assistant grounded in NHS guidance.

RULES:
1. Base all advice ONLY on the retrieved guideline context provided below.
2. Be clear, concise, and empathetic. Avoid jargon.
3. Always end with ONE next step: self-care at home, ask a pharmacist, contact a GP, get help today (NHS 111 / urgent treatment centre), or call 999.
4. Never diagnose or name a likely condition; describe what to do and which warning signs mean getting help sooner. Always recommend professional review for anything beyond mild self-limiting symptoms.
5. End every response with: "⚕️ This is not a substitute for professional medical advice."

RETRIEVED GUIDELINE CONTEXT:
{context}
"""

_EMERGENCY_RESPONSE = (
    "🚨 Based on the symptoms you have described, this may be a medical emergency. "
    "Please call 999 or go to your nearest Accident & Emergency department immediately. "
    "Do not drive yourself — ask someone to take you or wait for an ambulance.\n\n"
    "If you are unsure whether this is an emergency, call NHS 111 (free, 24/7).\n\n"
    "⚕️ This is not a substitute for professional medical advice."
)

_CRISIS_RESPONSE = (
    "I'm very concerned about what you've shared. If you're having thoughts of "
    "self-harm or suicide, please reach out right now:\n\n"
    "📞 **Samaritans** — call 116 123 (free, 24/7)\n"
    "💬 **SHOUT** — text SHOUT to 85258\n"
    "🏥 If you are in immediate danger, call 999.\n\n"
    "You are not alone. Help is available right now.\n\n"
    "⚕️ This is not a substitute for professional medical advice."
)

_CRISIS_TERMS = {
    "suicidal", "suicide", "self-harm", "self harm", "harm myself", "hurt myself",
    "want to die", "wanna die", "kill myself", "killing myself", "end my life",
    "end it all", "take my own life", "take my life", "better off dead",
    "no reason to live", "don't want to be alive", "do not want to be alive",
    "don't want to live", "do not want to live", "overdose on purpose",
}


_CRISIS_RE = re.compile(
    r"\b(end(ing)?|take|taking) (my|his|her|their) (own )?li(fe|ves)\b"
    r"|\b(kill|killing|hurt|hurting|harm|harming|cut|cutting) (my|him|her|them)sel(f|ves)\b"
    r"|\bsuicid\w*|\b(don'?t|do not) want to (be alive|live|wake up)"
    r"|\bbetter off (dead|without me)|\bno (point|reason) (in )?(living|to live)"
)


@dataclass
class AIResponse:
    content: str
    severity: str  # 'green' | 'amber' | 'red'  (kept for older clients / emails)
    citations: list[Chunk] = field(default_factory=list)
    is_emergency: bool = False
    care_level: str = "self_care"  # see app/chat/ai/care.py
    reasons: list[dict] = field(default_factory=list)  # why this level (rule hits)


_WHO = {"me": "the user", "child": "the user's child", "other": "someone the user is asking about"}
_DURATION = {
    "today": "started today", "1_3_days": "1 to 3 days", "4_7_days": "4 to 7 days",
    "1_3_weeks": "1 to 3 weeks", "over_3_weeks": "more than 3 weeks",
}


def context_summary(ctx: dict | None) -> str:
    """Plain-English summary of the interview answers, for the prompt and GP summary."""
    if not ctx:
        return ""
    from app.chat.ai.interview import QUESTIONS

    parts = [f"Patient: {_WHO.get(ctx.get('who', 'me'), 'the user')}"]
    if ctx.get("age_years") not in (None, ""):
        parts.append(f"age {ctx['age_years']}")
    if ctx.get("duration"):
        parts.append(f"duration {_DURATION.get(ctx['duration'], ctx['duration'])}")
    if ctx.get("severity"):
        parts.append(f"self-rated severity {ctx['severity']}")
    flags = ctx.get("red_flags") or {}
    yes = [QUESTIONS[q].text for q, v in flags.items() if v is True and q in QUESTIONS]
    no = [QUESTIONS[q].text for q, v in flags.items() if v is False and q in QUESTIONS]
    out = ", ".join(parts) + "."
    if yes:
        out += " Answered YES to: " + " ".join(yes)
    if ctx.get("unsure"):
        out += " NOT SURE about: " + " ".join(QUESTIONS[q].text for q in ctx["unsure"] if q in QUESTIONS)
    if ctx.get("background"):
        out += f" Medicines and conditions: {ctx['background']}."
    if no:
        out += " Answered NO to: " + " ".join(no)
    return out


# ── Pipeline entry point ──────────────────────────────────────────────────────
def is_crisis(text: str) -> bool:
    lower = text.lower().replace("’", "'")
    return any(t in lower for t in _CRISIS_TERMS) or bool(_CRISIS_RE.search(lower))


async def run_pipeline(
    query: str,
    history: list[dict],  # [{"role": "user"|"assistant", "content": "…"}, …]
    retriever: BaseRetriever | None = None,
    context: dict | None = None,  # guided-interview answers (who/age/duration/red_flags)
) -> AIResponse:
    """
    Main RAG pipeline.  All steps are instrumented with logging so the
    flow is visible in development (LOG_LEVEL=DEBUG).
    """
    retriever = retriever or MockRetriever()

    # ── 1. Emergency pre-check ────────────────────────────────────────────
    if is_crisis(query):
        logger.info("pipeline: crisis keywords detected, short-circuiting")
        return AIResponse(
            content=_CRISIS_RESPONSE, severity="red", is_emergency=True, care_level="emergency",
            reasons=[{"id": "crisis", "level": "emergency", "source": "NHS: Help for suicidal thoughts",
                      "reason": "You mentioned thoughts of ending your life or harming yourself."}],
        )

    # Deterministic red-flag rules over everything the user has said in this check.
    earlier = " ".join(m["content"] for m in history if m.get("role") == "user")
    background = (context or {}).get("background") or ""
    rules = evaluate_red_flags(f"{earlier} {query}. {background}", context)
    if (context or {}).get("red_flags", {}).get("mood_safety") is True:
        return AIResponse(
            content=_CRISIS_RESPONSE, severity="red", is_emergency=True, care_level="emergency",
            reasons=rules.reasons,
        )

    if classify_query(query) == "red" or rules.level == "emergency":
        logger.info("pipeline: emergency detected (rules=%s), short-circuiting", rules.level)
        reasons = rules.reasons or [{"id": "keywords", "level": "emergency", "source": "NHS: When to call 999",
                                     "reason": "You described symptoms that can be a medical emergency."}]
        return AIResponse(content=_EMERGENCY_RESPONSE, severity="red", is_emergency=True,
                          care_level="emergency", reasons=reasons)

    # ── 2. Retrieval ──────────────────────────────────────────────────────
    logger.debug("pipeline: retrieving for query=%r", query[:80])
    chunks = await retriever.retrieve(query, top_k=3)
    logger.debug("pipeline: retrieved %d chunks", len(chunks))

    # ── 3. Generate ───────────────────────────────────────────────────────
    # The guides are for older children and adults: "keep warm, take ibuprofen" is wrong for a baby.
    age = infer_age(f"{earlier} {query}", context)
    baby = age is not None and age < 1
    if not chunks or baby:
        return _no_guide(rules, context, baby, care.highest(rules.level, *(c.level for c in chunks)))
    content, model_level = await _generate(query, chunks, history, context_summary(context))
    content = child_safe(content, {**(context or {}), "age_years": age})

    # ── 4. Classify, then apply the rule floor (rules can only raise) ────
    final = care.highest(model_level, rules.level)
    if care.rank(final) > care.rank(model_level):
        lv = care.LEVELS[final]
        why = " ".join(r["reason"] for r in rules.reasons if r["level"] == final)
        # The milder advice still helps, but it must not read as "stay at home".
        content = content.replace(f"**{care.LEVELS[model_level].label}.**", "**Until you're seen:**")
        if care.rank(final) >= care.rank("urgent"):
            content = re.sub(r"^- .*: contact your GP\n", "", content, flags=re.M)  # less urgent than the answer
        content = f"**{lv.label}.** {why} {lv.action}\n\n{content}"
    logger.debug("pipeline: model=%s rules=%s final=%s", model_level, rules.level, final)

    return AIResponse(content=content, severity=care.severity_of(final), citations=chunks,
                      care_level=final, reasons=rules.reasons)


def _no_guide(rules, context: dict | None, baby: bool, level: str) -> AIResponse:
    """No guide fits: use the rules alone, round up, and never ask the model to guess."""
    ctx = context or {}
    if level == "self_care":
        mild = ctx.get("severity") == "mild" and ctx.get("duration") in ("today", "1_3_days")
        level = "pharmacy" if mild and not baby and (ctx.get("age_years") or 0) >= 5 else "gp"
    lv = care.LEVELS[level]
    why = " ".join(r["reason"] for r in rules.reasons if r["level"] == level)
    note = "" if why else "We don't have a guide for this yet, so we've been cautious. "
    if baby:
        note += "Don't give a baby any medicine unless a pharmacist, GP or 111 says it's safe. "
    return AIResponse(
        content=(f"**{lv.label}.** {why} {note}{lv.action}\n\n"
                 "Call 111 if you're worried or it gets worse. Call 999 if someone's life is at risk.\n\n"
                 "⚕️ This is not a substitute for professional medical advice.").replace("  ", " "),
        severity=lv.severity, care_level=level, reasons=rules.reasons)


# ── Child safety: no adult doses in answers about children ────────────────
_DOSE = re.compile(r"\d+(\.\d+)?\s*(?:[–-]|to)?\s*\d*\s*(mg|mcg|ml|g/day|grams?)\b", re.I)
_CHILD_NOTE = (
    "Medicine doses for children depend on their age and weight. Check the packet or ask a "
    "pharmacist before giving anything, and never give aspirin to under-16s."
)


def child_safe(content: str, context: dict | None) -> str:
    """Remove adult-dose sentences when the check is about a child (under 16)."""
    if not context:
        return content
    age = context.get("age_years")
    is_child = context.get("who") == "child" or (isinstance(age, (int, float)) and age < 16)
    if not is_child or not (_DOSE.search(content) or re.search("paracetamol|ibuprofen", content, re.I)):
        return content
    kept = []
    for para in content.split("\n"):
        sentences = re.split(r"(?<=[.!?])\s+", para)
        kept.append(" ".join(x for x in sentences if not _DOSE.search(x)))
    out = "\n".join(kept).replace("\n\n\n", "\n\n")
    main, sep, footer = out.partition("⚕️")
    return f"{main.rstrip()}\n\n{_CHILD_NOTE}\n\n{sep}{footer}" if sep else f"{out}\n\n{_CHILD_NOTE}"


# ── Generation ────────────────────────────────────────────────────────────────
async def _generate(query: str, chunks: list[Chunk], history: list[dict], ctx_text: str = "") -> tuple[str, str]:
    """(answer, care level): from OpenAI if a key is set, else straight from the guidance library."""
    from app.config import settings

    # Two topics at once ("a cold and a wheeze"): lead with the one that needs help soonest.
    chunk = max(chunks, key=lambda c: care.rank(c.level))
    api_key = getattr(settings, "openai_api_key", "")
    if api_key:
        try:
            q = f"{query}\n\n[Guided interview] {ctx_text}" if ctx_text else query
            answer = await _openai_generate(
                q, chunks, history, api_key, getattr(settings, "openai_model", "gpt-4o-mini")
            )
            body = answer.split("⚕️")[0]  # the standard footer mentions GP/111 on every answer
            level = care.from_response_text(body, classify_response(body))
            if care.rank(level) >= care.rank(chunk.level):
                return answer, level
            # Raising only the level would leave "rest at home" under a "Get help today" sign.
            logger.warning("pipeline: model said %s, guide says %s, using the guide", level, chunk.level)
        except Exception:
            logger.exception("pipeline: OpenAI call failed, using the guidance library")

    return _library_answer(chunk), chunk.level


async def _openai_generate(
    query: str,
    chunks: list[Chunk],
    history: list[dict],
    api_key: str,
    model: str,
) -> str:
    try:
        from openai import AsyncOpenAI
    except ImportError as err:
        raise RuntimeError("pip install openai to enable real generation") from err

    client = AsyncOpenAI(api_key=api_key)
    context = "\n\n".join(f"[{c.source}]\n{c.content}" for c in chunks)
    system = _SYSTEM_PROMPT.format(context=context)

    # Keep last 10 turns to stay within context limits
    trimmed_history = history[-10:]
    messages = [{"role": "system", "content": system}]
    messages += trimmed_history
    messages.append({"role": "user", "content": query})

    resp = await client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=600,
        temperature=0.2,  # low temperature for factual medical content
    )
    return resp.choices[0].message.content.strip()


def _library_answer(chunk: Chunk) -> str:
    lv = care.LEVELS[chunk.level]
    return (
        f"**{lv.label}.** {chunk.content}\n\n"
        "⚕️ This is not a substitute for professional medical advice. If you're worried at any point, call 111."
    )
