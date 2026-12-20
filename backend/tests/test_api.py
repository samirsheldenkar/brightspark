import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel

from app.config import settings
from app.db.database import create_db_engine, get_session
from app.db.seed import seed_database
from app.main import create_app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_brightspark.db"
    test_engine = create_db_engine(f"sqlite:///{db_file}")
    SQLModel.metadata.create_all(test_engine)
    with Session(test_engine) as s:
        seed_database(s)

    monkeypatch.setattr(settings, "llm_api_key", "")
    monkeypatch.setattr(settings, "parent_pin", "1234")

    app = create_app()

    def _override_session():
        with Session(test_engine) as s:
            yield s

    app.dependency_overrides[get_session] = _override_session
    with TestClient(app) as tc:
        yield tc


def _parse_sse(raw_text: str) -> list[tuple[str, dict]]:
    events: list[tuple[str, dict]] = []
    for block in raw_text.strip().split("\n\n"):
        if not block.strip():
            continue
        ev = "message"
        data = ""
        for line in block.splitlines():
            if line.startswith("event:"):
                ev = line[6:].strip()
            elif line.startswith("data:"):
                data = line[5:].strip()
        if data:
            events.append((ev, json.loads(data)))
    return events


def test_health_and_skills_endpoints(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["skills_count"] == 24
    assert body["llm_configured"] is False

    r_skills = client.get("/api/skills?year_band=Y4")
    assert r_skills.status_code == 200
    assert len(r_skills.json()) == 24


def test_session_lifecycle_learn_retry_and_parent_replay(client: TestClient):
    # Start a Learn NVR session
    r = client.post(
        "/api/sessions",
        json={"mode": "learn", "year_band": "Y4", "subject_filter": "nvr", "target_count": 3},
    )
    assert r.status_code == 200
    sid = r.json()["id"]

    # Fetch next sanitized question (must NOT contain answer or distractor_tag)
    q_res = client.get(f"/api/sessions/{sid}/next")
    assert q_res.status_code == 200
    q = q_res.json()
    assert "answer" not in q
    assert q["subject"] == "nvr"
    for opt in q["options"]:
        assert "distractor_tag" not in opt

    # Grade with first option (may be right or wrong)
    g1 = client.post(
        f"/api/sessions/{sid}/grade",
        json={"question_id": q["id"], "response": "A", "hints_used": 0, "time_ms": 4200},
    )
    assert g1.status_code == 200
    g1_body = g1.json()
    assert g1_body["is_retry"] is False
    attempt_id = g1_body["attempt_id"]
    first_attempts_count = g1_body["updated_mastery"]["attempts_count"]
    assert first_attempts_count == 1

    # In Learn mode, wrong attempts must NOT leak correct_answer or explanation
    if not g1_body["is_correct"]:
        assert g1_body["correct_answer"] is None
        assert g1_body["explanation"] is None

    # Fetch ground-truth answer via parent replay to test Learn retry
    rep_check = client.get(f"/api/parent/attempts/{attempt_id}", headers={"X-Parent-Pin": "1234"})
    assert rep_check.status_code == 200
    true_answer = rep_check.json()["question"]["answer"]

    # Retry in Learn mode: allowed, marked is_retry=True, does NOT increment mastery attempts_count
    g2 = client.post(
        f"/api/sessions/{sid}/grade",
        json={
            "question_id": q["id"],
            "response": true_answer,
            "hints_used": 1,
            "time_ms": 2000,
        },
    )
    assert g2.status_code == 200
    assert g2.json()["is_retry"] is True
    assert g2.json()["is_correct"] is True
    assert g2.json()["correct_answer"] == true_answer
    assert g2.json()["updated_mastery"]["attempts_count"] == 1

    # Offline SSE hint fallback (no LLM_API_KEY)
    sse_res = client.post(
        "/api/chat",
        json={"session_id": sid, "question_id": q["id"], "action": "hint", "hint_level": 1},
    )
    assert sse_res.status_code == 200
    events = _parse_sse(sse_res.text)
    ev_names = [e[0] for e in events]
    assert "tutor_token" in ev_names
    assert events[-1] == ("done", {"source": "deterministic_fallback"})

    # End session
    end_res = client.post(f"/api/sessions/{sid}/end")
    assert end_res.status_code == 200
    assert end_res.json()["ended_at"] is not None

    # Parent auth guard
    assert client.get("/api/parent/overview").status_code == 401
    assert client.get("/api/parent/overview", headers={"X-Parent-Pin": "9999"}).status_code == 401
    assert client.post("/api/parent/verify", headers={"X-Parent-Pin": "1234"}).status_code == 200

    # Parent overview + NVR visual replay
    ov = client.get("/api/parent/overview", headers={"X-Parent-Pin": "1234"})
    assert ov.status_code == 200
    assert len(ov.json()["skills"]) == 24

    rep = client.get(f"/api/parent/attempts/{attempt_id}", headers={"X-Parent-Pin": "1234"})
    assert rep.status_code == 200
    rep_body = rep.json()
    assert rep_body["question"]["answer"] == true_answer
    assert rep_body["question"]["options"][0]["content"]["type"] == "svg"

    # Settings update & reset
    patch = client.patch(
        "/api/parent/settings",
        headers={"X-Parent-Pin": "1234"},
        json={"difficulty_cap": 2, "daily_target": 20},
    )
    assert patch.status_code == 200
    assert patch.json()["difficulty_cap"] == 2

    rst = client.post(
        "/api/parent/reset",
        headers={"X-Parent-Pin": "1234"},
        json={"scope": "all"},
    )
    assert rst.status_code == 200


def test_practice_mode_forbids_double_grading(client: TestClient):
    sid = client.post(
        "/api/sessions",
        json={"mode": "practice", "year_band": "Y4", "subject_filter": "maths", "target_count": 5},
    ).json()["id"]
    q = client.get(f"/api/sessions/{sid}/next").json()

    r1 = client.post(
        f"/api/sessions/{sid}/grade",
        json={"question_id": q["id"], "response": "12", "hints_used": 0, "time_ms": 1500},
    )
    assert r1.status_code == 200

    r2 = client.post(
        f"/api/sessions/{sid}/grade",
        json={"question_id": q["id"], "response": "12", "hints_used": 0, "time_ms": 1500},
    )
    assert r2.status_code == 409


def test_mocked_llm_tool_call_side_channel_sse(client: TestClient, monkeypatch):
    from app.agents import orchestrator

    monkeypatch.setattr(settings, "llm_api_key", "sk-test-mock-key")

    class _FakeToolCall:
        def __init__(self):
            self.id = "call_123"
            self.type = "function"
            self.function = SimpleNamespace(
                name="generate_question",
                arguments=json.dumps({"skill_id": "nvr.series_single", "difficulty": 1}),
            )

        def model_dump(self):
            return {
                "id": self.id,
                "type": self.type,
                "function": {
                    "name": self.function.name,
                    "arguments": self.function.arguments,
                },
            }

    async def _fake_stream():
        for word in ["Look ", "at ", "the ", "pattern!"]:
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=word))])

    class _FakeCompletions:
        def __init__(self):
            self.calls = 0

        async def create(self, **kwargs):
            self.calls += 1
            if self.calls == 1:
                return SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content="", tool_calls=[_FakeToolCall()]))]
                )
            return _fake_stream()

    class _FakeClient:
        def __init__(self):
            self.chat = SimpleNamespace(completions=_FakeCompletions())

    monkeypatch.setattr(orchestrator, "create_openai_client", lambda: _FakeClient())

    sid = client.post(
        "/api/sessions",
        json={"mode": "learn", "year_band": "Y4", "subject_filter": "nvr", "target_count": 5},
    ).json()["id"]

    res = client.post(
        "/api/chat",
        json={"session_id": sid, "action": "freeform", "message": "Give me an NVR series puzzle"},
    )
    assert res.status_code == 200
    events = _parse_sse(res.text)
    ev_types = [e[0] for e in events]
    assert "question" in ev_types
    assert "tutor_token" in ev_types
    assert events[-1] == ("done", {"source": "llm"})

    pushed_q = next(payload for name, payload in events if name == "question")
    assert pushed_q["skill_id"] == "nvr.series_single"
    assert "answer" not in pushed_q
    tokens = "".join(payload["delta"] for name, payload in events if name == "tutor_token")
    assert "Look at the pattern!" == tokens


def test_spa_fallback_and_built_assets_served(client: TestClient):
    import re

    for route in ("/", "/parent", "/practice/nonexistent-session-id"):
        res = client.get(route)
        assert res.status_code == 200
        assert '<div id="root"></div>' in res.text

    html = client.get("/").text
    js_match = re.search(r'/assets/[^"]+\.js', html)
    css_match = re.search(r'/assets/[^"]+\.css', html)
    assert js_match is not None
    assert css_match is not None
    assert client.get(js_match.group(0)).status_code == 200
    assert client.get(css_match.group(0)).status_code == 200

    # Unknown API routes must still return 404, never index.html
    assert client.get("/api/does-not-exist").status_code == 404


def test_truncated_reasoning_model_hint_falls_back_cleanly(client: TestClient, monkeypatch):
    from app.agents import orchestrator

    monkeypatch.setattr(settings, "llm_api_key", "sk-test-mock-key")

    class _TruncatedCompletions:
        async def create(self, **kwargs):
            # Simulate a thinking model hitting finish_reason="length" after outputting "Let"
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        finish_reason="length",
                        message=SimpleNamespace(content="Let", tool_calls=None),
                    )
                ]
            )

    class _FakeClient:
        def __init__(self):
            self.chat = SimpleNamespace(completions=_TruncatedCompletions())

    monkeypatch.setattr(orchestrator, "create_openai_client", lambda: _FakeClient())

    sid = client.post(
        "/api/sessions",
        json={"mode": "learn", "year_band": "Y4", "subject_filter": "nvr", "target_count": 5},
    ).json()["id"]
    q = client.get(f"/api/sessions/{sid}/next").json()

    res = client.post(
        "/api/chat",
        json={"session_id": sid, "question_id": q["id"], "action": "hint", "hint_level": 1},
    )
    assert res.status_code == 200
    events = _parse_sse(res.text)
    full_text = "".join(p["delta"] for ev, p in events if ev == "tutor_token")
    assert len(full_text) > 20
    assert full_text.startswith("Hint 1:")
    assert events[-1] == ("done", {"source": "deterministic_fallback"})



