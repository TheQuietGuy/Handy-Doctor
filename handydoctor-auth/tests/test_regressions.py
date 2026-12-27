"""tests/test_regressions.py - one test per bug found in the December 2026 audit (see AUDIT.md)."""

import json
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.auth.jwt import create_access_token
from app.auth.oauth import OAuthUserInfo
from app.auth.password import hash_password
from app.chat.ai.interview import answered, plan
from app.chat.ai.pipeline import run_pipeline
from app.chat.ai.redflags import evaluate
from app.chat.models import ChatMessage, ChatSession
from app.database import Base, get_db, get_redis
from app.gdpr import worker as gdpr_worker
from app.gdpr.worker import _wipe_user, build_export_payload
from app.journal.models import SymptomEntry
from app.models import AccountDeletion, AuthProvider, NotificationPrefs, RefreshToken, User
from main import app
from tests.conftest import _make_redis_mock

engine = create_async_engine("sqlite+aiosqlite:///:memory:")
Session = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


async def _db():
    async with Session() as s:
        try:
            yield s
            await s.commit()
        except Exception:
            await s.rollback()
            raise


@pytest_asyncio.fixture
async def client(monkeypatch):
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.create_all)
    monkeypatch.setattr(gdpr_worker, "AsyncSessionLocal", Session)
    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_redis] = _make_redis_mock
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    with patch("app.email.sender._send", AsyncMock()):
        async with AsyncClient(transport=transport, base_url="https://test") as c:
            yield c
    app.dependency_overrides.clear()
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.drop_all)


async def _user(**kw) -> User:
    async with Session() as db:
        u = User(**{"email": "a@example.com", "full_name": "Ann Example", "is_email_verified": True,
                    "password_hash": hash_password("Test1234!"), "auth_provider": AuthProvider.local, **kw})
        db.add(u)
        await db.flush()
        db.add(NotificationPrefs(user_id=u.id))
        await db.commit()
        return u


def _auth(u: User) -> dict:
    return {"Authorization": f"Bearer {create_access_token(u.id)}"}


async def _check(client, h, text, context=None) -> tuple[str, dict]:
    sid = (await client.post("/api/chat/sessions", headers=h)).json()["id"]
    body = {"content": text} | ({"context": context} if context else {})
    r = await client.post(f"/api/chat/sessions/{sid}/messages", headers=h, json=body)
    return sid, r.json()["assistant_message"]


# -- privacy -------------------------------------------------------------------
async def test_wipe_deletes_chats_and_journal(client):
    u = await _user()
    h = _auth(u)
    await _check(client, h, "runny nose")
    await client.post("/api/journal", headers=h, json={"symptom": "Cough", "severity": 4})
    async with Session() as db:
        d = AccountDeletion(user_id=u.id, execute_after=datetime.now(UTC) - timedelta(seconds=1))
        db.add(d)
        await db.commit()
    await _wipe_user(u.id, d.id)
    async with Session() as db:
        for model in (ChatSession, ChatMessage, SymptomEntry):
            assert (await db.execute(select(func.count()).select_from(model))).scalar_one() == 0


async def test_export_contains_chats(client):
    u = await _user()
    await _check(client, _auth(u), "runny nose since Monday")
    async with Session() as db:
        assert "runny nose since Monday" in json.dumps(await build_export_payload(db, u), default=str)


async def test_deletion_can_be_requested_again_after_cancelling(client):
    h = _auth(await _user())
    body = {"current_password": "Test1234!"}
    assert (await client.post("/api/accounts/me/request-deletion", headers=h, json=body)).status_code == 201
    assert (await client.delete("/api/accounts/me/cancel-deletion", headers=h)).status_code == 200
    assert (await client.post("/api/accounts/me/request-deletion", headers=h, json=body)).status_code == 201


# -- sign-in -------------------------------------------------------------------
async def test_logout_revokes_the_refresh_token(client):
    await _user()
    r = await client.post("/api/accounts/login", json={"email": "a@example.com", "password": "Test1234!"})
    await client.post("/api/accounts/logout", headers={"Authorization": f"Bearer {r.json()['access_token']}"})
    async with Session() as db:
        assert (await db.execute(select(func.count()).select_from(RefreshToken))).scalar_one() == 0


async def test_google_sign_in_takes_over_an_unverified_account(client):
    """Someone who pre-registers your address must not keep a working password."""
    u = await _user(is_email_verified=False)
    info = OAuthUserInfo("google-1", "a@example.com", "Ann Example")
    with patch("app.routers.accounts.exchange_google_code", AsyncMock(return_value=info)):
        await client.get("/api/accounts/oauth/google/callback?code=c&state=s")
    async with Session() as db:
        fresh = await db.get(User, u.id)
        assert fresh.is_email_verified and fresh.password_hash is None


async def test_unknown_gender_is_rejected_not_a_crash(client):
    h = _auth(await _user())
    assert (await client.patch("/api/accounts/me", headers=h, json={"gender": "other"})).status_code == 422
    assert (await client.patch("/api/accounts/me", headers=h, json={"gender": "non_binary"})).status_code == 200


# -- chat ----------------------------------------------------------------------
async def test_question_and_answer_have_distinct_ordered_times(client):
    h = _auth(await _user())
    sid, _ = await _check(client, h, "runny nose")
    async with Session() as db:
        rows = (await db.execute(select(ChatMessage).order_by(ChatMessage.created_at))).scalars().all()
    assert [m.role for m in rows] == ["user", "assistant"]
    assert rows[0].created_at < rows[1].created_at


async def test_feeling_better_does_not_cancel_an_emergency(client):
    """Stroke and heart attack symptoms can fade and still need 999."""
    h = _auth(await _user())
    sid, first = await _check(client, h, "my face is drooping and my speech is slurred")
    assert first["care_level"] == "emergency"
    r = await client.post(f"/api/chat/sessions/{sid}/checkin", headers=h, json={"status": "better"})
    assert r.json()["assistant_message"]["care_level"] == "emergency"


# -- triage text ---------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "I've had a fever for a week",                                  # "wee" in "week"
    "I'm tired, my legs ache and I have a fever, spreading to my back",  # "red" in "tired"
])
def test_words_inside_other_words_do_not_fire_rules(text):
    assert not {r["id"] for r in evaluate(text).reasons} & {"kidney", "cellulitis"}


def test_interview_does_not_ask_urine_questions_about_weeks():
    ids = [q["id"] for q in plan("sore knee for three weeks")["questions"]]
    assert "blood_pee" not in ids


@pytest.mark.parametrize("text", [
    "My fever has not gone and neck is stiff",
    "no idea why slurred speech started",
    "I'm not sure but slurred speech maybe",
])
def test_unrelated_negatives_do_not_hide_red_flags(text):
    assert evaluate(text).level == "emergency"


@pytest.mark.parametrize("text,context", [
    ("my baby is floppy", None),
    ("she is floppy", {"who": "child", "red_flags": {}}),
])
def test_child_rules_apply_when_age_is_missing(text, context):
    assert evaluate(text, context).level == "emergency"


def test_infant_fever_is_read_from_the_text():
    assert evaluate("my 2 month old has a fever").level == "urgent"


@pytest.mark.parametrize("text", [
    "I took too many tablets", "my son swallowed bleach", "I am coughing blood",
    "tearing pain between my shoulder blades",
])
async def test_missing_emergencies(text):
    assert (await run_pipeline(text, [])).care_level == "emergency"


async def test_reduced_baby_movement_is_urgent():
    r = await run_pipeline("I'm pregnant and not feeling the baby move as much", [])
    assert r.care_level == "urgent"


async def test_negated_chest_pain_is_not_an_emergency():
    assert (await run_pipeline("mild headache, no chest pain", [])).care_level != "emergency"


@pytest.mark.parametrize("text", ["my knee pain is annoying", "I have toothache", "I have a nosebleed"])
async def test_unmatched_symptoms_do_not_get_unrelated_advice(text):
    r = await run_pipeline(text, [])
    assert not any(("Cold" in c.source or "Chest" in c.source) for c in r.citations)
    assert r.care_level != "emergency"


async def test_adult_doses_removed_when_only_the_text_mentions_a_child():
    assert "500" not in (await run_pipeline("my toddler has a cold", [])).content


def test_not_sure_about_a_warning_sign_rounds_up():
    ctx = {"who": "me", "age_years": 30, "severity": "mild", "duration": "today"}
    assert evaluate("headache", ctx | {"unsure": ["stiff_neck"]}).level == "urgent"
    assert evaluate("headache", ctx | {"unsure": ["fever"]}).level == "self_care"


async def test_background_counts_towards_the_level():
    r = await run_pipeline("I have a cold and a temperature", [], context={"background": "having chemotherapy"})
    assert r.care_level == "urgent"


async def test_two_topics_use_the_more_urgent_one():
    assert (await run_pipeline("I have a runny nose, sneezing and a wheeze", [])).care_level == "urgent"


@pytest.mark.parametrize("text, ctx, level", [
    ("I have type 1 diabetes and I'm vomiting and very thirsty", None, "emergency"),
    ("I'm diabetic and keep being sick", None, "urgent"),
    ("I've had a fever for a week", None, "urgent"),
    ("I feel achy", {"red_flags": {"fever": True}, "duration": "4_7_days"}, "urgent"),
    ("I've had a fever since yesterday", None, "self_care"),
])
def test_diabetes_and_long_fever(text, ctx, level):
    assert evaluate(text, ctx).level == level


async def test_raised_answer_does_not_also_say_stay_at_home():
    r = await run_pipeline("tummy pain", [], context={"red_flags": {"lower_right": True}})
    assert r.care_level == "urgent"
    assert "Look after yourself at home" not in r.content
    r = await run_pipeline("headache", [], context={"unsure": ["stiff_neck"]})
    assert ": contact your GP" not in r.content and ": call 999" in r.content


def test_gp_summary_keeps_no_and_unsure_answers_with_their_wording():
    out = answered({"who": "child", "red_flags": {"stiff_neck": False}, "unsure": ["fever"]})
    assert [(x["answer"], x["text"][:8]) for x in out] == [("no", "Do they "), ("unsure", "Do they ")]


@pytest.mark.parametrize("text", ["I want to end my life", "I’ve been thinking about suicide", "chest pain spreading to my arm"])
def test_no_questions_before_crisis_or_emergency_help(text):
    assert plan(text)["emergency"] is True


@pytest.mark.parametrize("age, level", [(0.1, "urgent"), (0.75, "gp")])
async def test_babies_never_get_adult_self_care_advice(age, level):
    r = await run_pipeline("My child has a temperature of 38.5°C", [], context={"who": "child", "age_years": age})
    assert r.care_level == level
    assert "ibuprofen" not in r.content.lower() and "keep warm" not in r.content.lower()
    assert "Don't give a baby any medicine" in r.content


async def test_baby_level_is_never_below_the_guide():
    r = await run_pipeline("my baby is wheezing", [], context={"who": "child", "age_years": 0.75})
    assert r.care_level == "urgent"


async def test_checkin_note_remembers_the_child_is_a_baby(client):
    h = _auth(await _user())
    sid = (await client.post("/api/chat/sessions", headers=h, json={})).json()["id"]
    await client.post(f"/api/chat/sessions/{sid}/messages", headers=h,
                      json={"content": "a mild cough", "context": {"who": "child", "age_years": 0.1}})
    r = await client.post(f"/api/chat/sessions/{sid}/checkin", headers=h,
                          json={"status": "better", "note": "temperature of 38.5"})
    assert r.json()["assistant_message"]["care_level"] == "urgent"


@pytest.mark.parametrize("answer, level", [
    ("Rest at home and drink plenty.", "urgent"),       # milder than the guide: not used
    ("Call 999 now.", "emergency"),                     # more urgent than the guide: kept
])
async def test_model_can_raise_the_guide_level_but_never_lower_it(monkeypatch, answer, level):
    from app.chat.ai import pipeline
    from app.config import settings

    async def fake(*_):
        return answer

    monkeypatch.setattr(settings, "openai_api_key", "test")
    monkeypatch.setattr(pipeline, "_openai_generate", fake)
    r = await run_pipeline("I am wheezing", [])
    assert r.care_level == level
    assert (answer in r.content) == (level == "emergency")
