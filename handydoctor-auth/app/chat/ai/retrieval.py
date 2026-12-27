"""
app/chat/ai/retrieval.py — Retrieval layer for the RAG pipeline.

Architecture
────────────
BaseRetriever       Abstract interface — swap implementations without
                    touching the pipeline.

MockRetriever       Zero-dependency implementation used in development
                    and tests.  Scores each chunk in the knowledge base
                    by counting keyword overlaps with the query, returns
                    the top-k highest-scoring chunks.  Different queries
                    genuinely return different, relevant context — it's
                    not just random rotation.

ChromaRetriever     Stub for a real vector-store integration (Chroma).
                    Swap in by setting VECTOR_STORE=chroma in .env and
                    providing CHROMA_HOST / OPENAI_API_KEY.

Each retrieved chunk carries:
  • content  — the raw guideline text used to ground the LLM prompt
  • source   — human-readable citation ("NHS: Chest pain")
  • url      — link to the original guideline
  • score    — relevance score (0–1)
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.chat.ai.redflags import matches


@dataclass
class Chunk:
    content: str
    source: str
    url: str
    score: float = 0.0
    level: str = "gp"  # usual care level for the topic (built-in library only)


class BaseRetriever(ABC):
    @abstractmethod
    async def retrieve(self, query: str, top_k: int = 3) -> list[Chunk]:
        """Return the top-k most relevant chunks for *query*."""


# ── Guidance library ──────────────────────────────────────────────────────────
# Short summaries in our own words of the linked NHS pages (checked December 2026).  They are
# not NHS text, so the UI links to the page instead of presenting them as NHS wording.
# No prescription medicines, and no NICE text: its open licence excludes use with AI.
# `level` is the usual starting point for the topic; red-flag rules can only raise it.
_KB: list[dict] = [
    {
        "keywords": ["cold", "flu", "runny nose", "blocked nose", "sneezing", "cough", "fever", "temperature"],
        "level": "self_care",
        "content": (
            "Rest, keep warm and drink plenty. Paracetamol or ibuprofen can ease aches and a temperature; "
            "follow the packet. Antibiotics don't help with colds or flu. Most people feel better within 1 to 2 weeks.\n\n"
            "**Get help sooner if**\n"
            "- a cough lasts more than 3 weeks: contact your GP\n"
            "- your temperature stays high for more than 3 days, or you feel much worse: call 111\n"
            "- you're struggling to breathe, or have chest pain: call 999"
        ),
        "source": "NHS: Common cold",
        "url": "https://www.nhs.uk/conditions/common-cold/",
    },
    {
        "keywords": ["sore throat", "throat hurts", "swollen glands", "tonsil"],
        "level": "pharmacy",
        "content": (
            "Cool or warm drinks, soft food and paracetamol or ibuprofen can ease a sore throat. It usually gets better "
            "within a week. A pharmacist can check it and, for people aged 5 and over, treat it without a GP appointment.\n\n"
            "**Get help sooner if**\n"
            "- it isn't better after a week, or keeps coming back: contact your GP\n"
            "- you feel hot and shivery and very unwell: call 111\n"
            "- you can't swallow, are drooling, or have trouble breathing: call 999"
        ),
        "source": "NHS: Sore throat",
        "url": "https://www.nhs.uk/symptoms/sore-throat/",
    },
    {
        "keywords": ["chest pain", "chest tightness", "angina", "palpitation"],
        "level": "urgent",
        "content": (
            "Chest pain has many causes, and it's always worth getting it checked.\n\n"
            "**Call 999 if**\n"
            "- the pain is sudden and doesn't go away\n"
            "- it spreads to your arm, neck, jaw, stomach or back\n"
            "- you also feel sweaty, sick, light-headed or short of breath"
        ),
        "source": "NHS: Chest pain",
        "url": "https://www.nhs.uk/symptoms/chest-pain/",
    },
    {
        "keywords": ["headache", "migraine", "head pain", "head hurts"],
        "level": "self_care",
        "content": (
            "Drink water, rest somewhere quiet and dim, and take paracetamol or ibuprofen if you need to; follow the packet. "
            "Try to eat regularly and take breaks from screens.\n\n"
            "**Get help sooner if**\n"
            "- headaches keep coming back or painkillers don't help: contact your GP\n"
            "- it started after a blow to the head, or it hurts more when you cough: call 111\n"
            "- it came on suddenly and is the worst you've had, or you have a stiff neck, a high temperature, confusion, "
            "weakness or trouble seeing or speaking: call 999"
        ),
        "source": "NHS: Headaches",
        "url": "https://www.nhs.uk/symptoms/headaches/",
    },
    {
        "keywords": ["stomach", "tummy", "abdominal pain", "belly", "nausea", "vomiting", "being sick", "diarrhoea"],
        "level": "self_care",
        "content": (
            "Rest and take small, frequent sips of fluid. Eat when you feel able. A pharmacist can suggest rehydration sachets. "
            "Stay off work or school until 2 days after the last vomiting or diarrhoea.\n\n"
            "**Get help sooner if**\n"
            "- diarrhoea lasts more than 7 days, or vomiting more than 2 days: call 111\n"
            "- you can't keep fluids down, or there's blood in your poo: call 111\n"
            "- pain settles low on the right side: get help today\n"
            "- the pain is sudden and severe, or you vomit blood: call 999"
        ),
        "source": "NHS: Stomach ache",
        "url": "https://www.nhs.uk/symptoms/stomach-ache/",
    },
    {
        "keywords": ["rash", "skin", "eczema", "hives", "itching", "itchy", "allergic", "insect bite", "sting"],
        "level": "pharmacy",
        "content": (
            "Keep the area cool and try not to scratch. For dry or itchy skin, use a plain moisturiser often. A pharmacist can "
            "look at it, suggest something for the itch, and treat some infected insect bites.\n\n"
            "**Get help sooner if**\n"
            "- it isn't improving after a week, or keeps coming back: contact your GP\n"
            "- the skin is hot, painful, and the redness is spreading: call 111\n"
            "- it doesn't fade when you press a glass on it, or your face, lips or throat swell: call 999"
        ),
        "source": "NHS: Hives",
        "url": "https://www.nhs.uk/conditions/hives/",
    },
    {
        "keywords": ["back pain", "backache", "back ache", "lower back", "sciatica", "back hurts"],
        "level": "self_care",
        "content": (
            "Keep moving and carry on with daily activities as much as you can; long bed rest makes it worse. Heat or a cold pack "
            "can help. An anti-inflammatory such as ibuprofen may ease it if it's safe for you. A pharmacist can advise. It "
            "usually improves within a few weeks.\n\n"
            "**Get help sooner if**\n"
            "- it isn't improving after a few weeks: contact your GP\n"
            "- you also have a high temperature, or feel generally unwell: call 111\n"
            "- you're numb around your bottom or genitals, can't pee or control your bowels, or both legs are weak: call 999"
        ),
        "source": "NHS: Back pain",
        "url": "https://www.nhs.uk/conditions/back-pain/",
    },
    {
        "keywords": ["breathless", "short of breath", "shortness of breath", "asthma", "wheezing", "wheeze", "wheezy"],
        "level": "urgent",
        "content": (
            "New or worse breathlessness should be checked the same day. If you have asthma, follow your action plan and use your "
            "reliever inhaler as it says.\n\n"
            "**Call 999 if**\n"
            "- you can't finish a sentence, or you're gasping or choking\n"
            "- your lips or skin turn blue, grey or very pale\n"
            "- your reliever inhaler isn't helping\n"
            "- you have chest pain or feel confused"
        ),
        "source": "NHS: Shortness of breath",
        "url": "https://www.nhs.uk/symptoms/shortness-of-breath/",
    },
    {
        "keywords": ["anxiety", "anxious", "stress", "stressed", "panic", "depression", "depressed", "low mood", "feeling low"],
        "level": "gp",
        "content": (
            "This is common, and it can get better with the right support. Talking to someone you trust, moving your body and "
            "regular sleep can all help. In England you can refer yourself to NHS Talking Therapies without seeing a GP. "
            "See a GP if you've felt this way for more than 2 weeks or it's affecting daily life.\n\n"
            "**Get help now if**\n"
            "- you feel you can't keep yourself safe: call 999\n"
            "- you need to talk to someone: Samaritans, 116 123, free at any time\n"
            "- you need urgent mental health support: call 111 and choose the mental health option"
        ),
        "source": "NHS: Mental health",
        "url": "https://www.nhs.uk/mental-health/",
    },
    {
        "keywords": ["pee", "peeing", "urine", "urinary", "uti", "cystitis", "bladder"],
        "level": "gp",
        "content": (
            "Drink enough so you pee pale, clear urine, and use paracetamol for pain if you need it. Women aged 16 to 64 who aren't "
            "pregnant can often be treated by a pharmacist. Everyone else should see a GP.\n\n"
            "**Get help sooner if**\n"
            "- it isn't improving after 2 days: contact your GP\n"
            "- you have a high temperature, pain in your back or side, or feel sick: call 111\n"
            "- you're confused or very drowsy: call 999"
        ),
        "source": "NHS: Urinary tract infections",
        "url": "https://www.nhs.uk/conditions/urinary-tract-infections-utis/",
    },
    {
        "keywords": ["sleep", "insomnia", "tired", "fatigue", "exhausted"],
        "level": "self_care",
        "content": (
            "Keep the same bedtime and wake-up time every day, make the room dark and quiet, and avoid screens, caffeine and "
            "alcohol before bed.\n\n"
            "**Get help sooner if**\n"
            "- you've felt this way for more than 4 weeks, or it's affecting daily life: contact your GP\n"
            "- you've also lost weight without trying: contact your GP"
        ),
        "source": "NHS: Insomnia",
        "url": "https://www.nhs.uk/conditions/insomnia/",
    },
    {
        "keywords": ["toothache", "tooth", "teeth", "gum", "dental"],
        "level": "pharmacy",
        "content": (
            "Eat soft food, avoid very hot, cold or sweet things, and ask a pharmacist about pain relief. Book a dentist if it "
            "lasts more than 2 days. GPs can't treat teeth.\n\n"
            "**Get help sooner if**\n"
            "- painkillers don't help, you have a high temperature, or your cheek or jaw is swollen: call your dentist, or 111 if you can't get an appointment\n"
            "- there's swelling around your eye or neck, or you find it hard to breathe, swallow or speak: call 999"
        ),
        "source": "NHS: Toothache",
        "url": "https://www.nhs.uk/symptoms/toothache/",
    },
    {
        "keywords": ["nosebleed", "nose bleed", "nose is bleeding", "bleeding nose"],
        "level": "self_care",
        "content": (
            "Sit down, lean forward, and pinch your nose just above the nostrils for 10 to 15 minutes. Breathe through your mouth. "
            "Don't lie down or tip your head back.\n\n"
            "**Get help sooner if**\n"
            "- they keep happening, you take a blood thinner, or it's a child under 2: contact your GP\n"
            "- it lasts longer than 15 minutes, is very heavy, or started after a blow to the head: go to A&E\n"
            "- you feel weak or dizzy, or can't breathe properly: call 999"
        ),
        "source": "NHS: Nosebleed",
        "url": "https://www.nhs.uk/conditions/nosebleed/",
    },
    {
        "keywords": ["earache", "ear ache", "ear pain", "ear infection", "ear hurts"],
        "level": "pharmacy",
        "content": (
            "Paracetamol or ibuprofen and a warm flannel can ease the pain. Don't put anything in the ear. A pharmacist can check "
            "it, and can treat some ear infections in people aged 1 to 17.\n\n"
            "**Get help sooner if**\n"
            "- it lasts more than 2 to 3 days, fluid is coming out, or you feel generally unwell: call 111 or your GP\n"
            "- a child under 2 has pain in both ears: call 111 or your GP"
        ),
        "source": "NHS: Earache",
        "url": "https://www.nhs.uk/symptoms/earache/",
    },
    {
        "keywords": ["knee"],
        "level": "self_care",
        "content": (
            "Rest it and avoid putting too much weight on it. Hold an ice pack in a towel against it for up to 20 minutes every "
            "2 to 3 hours. A pharmacist can suggest pain relief.\n\n"
            "**Get help sooner if**\n"
            "- it isn't better in a few weeks: contact your GP\n"
            "- it's very painful, badly swollen or a different shape, or you can't move it or stand on it: call 111\n"
            "- it's hot and red and you have a high temperature: call 111 now"
        ),
        "source": "NHS: Knee pain",
        "url": "https://www.nhs.uk/symptoms/knee-pain/",
    },
    {
        "keywords": ["sinus", "sinuses", "sinusitis"],
        "level": "pharmacy",
        "content": (
            "Rest, drink plenty and try rinsing your nose with a salt water solution. A pharmacist can suggest a decongestant and, "
            "for people aged 12 and over, assess and treat sinusitis. It usually clears within 4 weeks.\n\n"
            "**Get help sooner if**\n"
            "- it isn't improving after 3 weeks, or keeps coming back: contact your GP\n"
            "- you have swelling around your eyes, or feel very unwell: call 111"
        ),
        "source": "NHS: Sinusitis",
        "url": "https://www.nhs.uk/conditions/sinusitis-sinus-infection/",
    },
]


# ── Keyword retriever ────────────────────────────────────────────────────────────
class MockRetriever(BaseRetriever):
    """
    Keyword retriever.  Counts how many of each chunk's keyword phrases appear
    in the query and returns the top-k chunks by score, or none.

    Good enough for development and testing — produces contextually relevant
    responses (a chest-pain query gets cardiac guidelines, not UTI guidelines).
    """

    async def retrieve(self, query: str, top_k: int = 3) -> list[Chunk]:
        lower = query.lower().replace("’", "'")
        scored: list[Chunk] = []

        for entry in _KB:
            # Whole phrases only: matching the single word "pain" gave chest-pain advice for a knee.
            hits = sum(matches(rf"\b{re.escape(k)}(s|es)?\b", lower) for k in entry["keywords"])
            if hits == 0:
                continue
            score = hits / len(entry["keywords"])
            scored.append(
                Chunk(
                    content=entry["content"],
                    source=entry["source"],
                    url=entry["url"],
                    score=score,
                    level=entry["level"],
                )
            )

        scored.sort(key=lambda c: c.score, reverse=True)

        # No match returns nothing; the generator then says so instead of citing an unrelated page.
        return scored[:top_k]


# ── Chroma retriever stub (swap in when ready) ────────────────────────────────
class ChromaRetriever(BaseRetriever):
    """
    Real vector-store retriever backed by the indexed NHS/NICE/WHO collection.

    Requirements
    ------------
    1. Run the ingestion pipeline:
           python scripts/ingest/run.py --all
    2. Start Chroma:
           docker run -p 8001:8000 chromadb/chroma
    3. Set environment variables:
           CHROMA_HOST=localhost   (or the docker service name in prod)
           CHROMA_PORT=8001
           OPENAI_API_KEY=sk-...   (optional; falls back to TF-IDF)
    """

    def __init__(self) -> None:
        import os

        from scripts.ingest.embedder import get_embedder
        from scripts.ingest.store import VectorStore

        self._store = VectorStore(
            host=os.environ.get("CHROMA_HOST", "localhost"),
            port=int(os.environ.get("CHROMA_PORT", "8001")),
        )
        self._embedder = get_embedder()

    async def retrieve(self, query: str, top_k: int = 3) -> list[Chunk]:
        embedding = self._embedder.embed_query(query)
        results = self._store.query(embedding, top_k=top_k)
        return [Chunk(content=r.text, source=r.title, url=r.url, score=r.score) for r in results]
