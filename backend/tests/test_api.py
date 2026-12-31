import json
import re
from datetime import timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlmodel import Session

import app.main as app_main
from app.config import settings
from app.db.database import create_db_engine, get_session
from app.db.models import Attempt, PendingQuestion, PracticeSession
from app.db.seed import DEFAULT_ACCOUNT_ID, seed_database
from app.main import create_app

PIN = "468213"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_url = f"sqlite:///{tmp_path / 'test_brightspark.db'}"
    test_engine = create_db_engine(db_url)

    monkeypatch.setattr(settings, "llm_api_key", "")
    monkeypatch.setattr(settings, "parent_pin", PIN)
    monkeypatch.setattr(settings, "app_username", "")
    monkeypatch.setattr(settings, "app_password", "")
    monkeypatch.setattr(settings, "database_url", db_url)
    monkeypatch.setattr(app_main, "engine", test_engine)

    app = create_app()

    def _override_session():
        with Session(test_engine) as s:
            yield s

    app.dependency_overrides[get_session] = _override_session
    with TestClient(app) as tc:
        tc.test_engine = test_engine
        login_res = tc.post("/api/auth/login", json={"password": PIN})
        assert login_res.status_code == 200, login_res.text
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


def _tokens(events) -> str:
    return "".join(p["delta"] for ev, p in events if ev == "tutor_token")


def _full_question(client: TestClient, qid: str) -> dict:
    with Session(client.test_engine) as s:
        return json.loads(s.get(PendingQuestion, qid).question_json)


def _wrong_response(full_q: dict) -> str:
    if full_q["interaction"] == "mcq":
        return next(o["id"] for o in full_q["options"] if o["id"] != full_q["answer"])
    return "definitely wrong 999999"


def _new_session(client: TestClient, **kw) -> str:
    body = {"mode": "learn", "year_band": "Y4", "subject_filter": "nvr", "target_count": 5, **kw}
    r = client.post("/api/sessions", json=body)
    assert r.status_code == 200, r.text
    return r.json()["id"]


def _parent_auth(client: TestClient) -> dict:
    r = client.post("/api/parent/verify", headers={"X-Parent-Pin": PIN})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _chat(client: TestClient, **body):
    return client.post("/api/chat", json=body)


# ---------------------------------------------------------------- existing behaviour


def test_health_and_skills_endpoints(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["db_ok"] is True
    assert body["skills_count"] == 32
    assert body["llm_configured"] is False

    r_skills = client.get("/api/skills?year_band=Y4")
    assert r_skills.status_code == 200
    assert len(r_skills.json()) == 32


def test_session_lifecycle_learn_retry_and_parent_replay(client: TestClient):
    sid = _new_session(client, target_count=3)

    q = client.get(f"/api/sessions/{sid}/next").json()
    assert "answer" not in q
    assert q["subject"] == "nvr"
    assert q["hints_given"] == 0
    for opt in q["options"]:
        assert "distractor_tag" not in opt
    full_q = _full_question(client, q["id"])
    true_answer = full_q["answer"]

    g1 = client.post(
        f"/api/sessions/{sid}/grade",
        json={"question_id": q["id"], "response": _wrong_response(full_q), "time_ms": 4200},
    )
    assert g1.status_code == 200
    g1_body = g1.json()
    assert g1_body["is_retry"] is False and g1_body["is_correct"] is False
    assert g1_body["correct_answer"] is None
    assert g1_body["explanation"] is None
    assert g1_body["can_retry"] is True
    assert g1_body["updated_mastery"]["attempts_count"] == 1
    attempt_id = g1_body["attempt_id"]

    g2 = client.post(
        f"/api/sessions/{sid}/grade",
        json={"question_id": q["id"], "response": true_answer, "hints_used": 1, "time_ms": 2000},
    )
    assert g2.status_code == 200
    assert g2.json()["is_retry"] is True
    assert g2.json()["is_correct"] is True
    assert g2.json()["correct_answer"] == true_answer
    assert g2.json()["can_retry"] is False
    assert g2.json()["updated_mastery"]["attempts_count"] == 1

    sse_res = _chat(client, session_id=sid, question_id=q["id"], action="hint", hint_level=1)
    assert sse_res.status_code == 200
    events = _parse_sse(sse_res.text)
    assert "tutor_token" in [e[0] for e in events]
    assert events[-1] == ("done", {"source": "deterministic_fallback"})

    end_res = client.post(f"/api/sessions/{sid}/end")
    assert end_res.status_code == 200
    assert end_res.json()["ended_at"] is not None

    # Parent auth guard: raw PINs are no longer accepted on data endpoints.
    assert client.get("/api/parent/overview").status_code == 401
    assert client.get("/api/parent/overview", headers={"X-Parent-Pin": PIN}).status_code == 401
    auth = _parent_auth(client)

    ov = client.get("/api/parent/overview", headers=auth)
    assert ov.status_code == 200
    ov_body = ov.json()
    assert len(ov_body["skills"]) == 32
    nvr = next(p for p in ov_body["subject_pacing"] if p["subject"] == "nvr")
    assert nvr["attempts_count"] == 1 and nvr["accuracy_pct"] == 0.0 and nvr["avg_time_ms"] == 4200
    assert ov_body["recent_attempts"][0]["id"] == attempt_id

    rep = client.get(f"/api/parent/attempts/{attempt_id}", headers=auth)
    assert rep.status_code == 200
    rep_body = rep.json()
    assert rep_body["question"]["answer"] == true_answer
    assert rep_body["question"]["options"][0]["content"]["type"] == "svg"

    patch = client.patch(
        "/api/parent/settings", headers=auth, json={"difficulty_cap": 2, "daily_target": 20}
    )
    assert patch.status_code == 200
    assert patch.json()["difficulty_cap"] == 2

    rst = client.post("/api/parent/reset", headers=auth, json={"scope": "all"})
    assert rst.status_code == 200


def test_practice_mode_forbids_double_grading(client: TestClient):
    sid = _new_session(client, mode="practice", subject_filter="maths")
    q = client.get(f"/api/sessions/{sid}/next").json()

    r1 = client.post(f"/api/sessions/{sid}/grade", json={"question_id": q["id"], "response": "12"})
    assert r1.status_code == 200
    r2 = client.post(f"/api/sessions/{sid}/grade", json={"question_id": q["id"], "response": "12"})
    assert r2.status_code == 409


def _fake_llm(monkeypatch, completions):
    from app.agents import orchestrator

    monkeypatch.setattr(settings, "llm_api_key", "sk-test-mock-key")

    class _FakeClient:
        def __init__(self):
            self.chat = SimpleNamespace(completions=completions)

    monkeypatch.setattr(orchestrator, "create_openai_client", lambda: _FakeClient())


class _FakeToolCall:
    def __init__(self, arguments: str, name: str = "generate_question", call_id: str = "call_123"):
        self.id = call_id
        self.type = "function"
        self.function = SimpleNamespace(name=name, arguments=arguments)

    def model_dump(self):
        return {
            "id": self.id,
            "type": self.type,
            "function": {"name": self.function.name, "arguments": self.function.arguments},
        }


class _ToolThenStream:
    def __init__(self, tool_calls):
        self.tool_calls = tool_calls
        self.calls: list[dict] = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if len(self.calls) == 1:
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="", tool_calls=self.tool_calls))]
            )

        async def _stream():
            for word in ["Look ", "at ", "the ", "pattern!"]:
                yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=word))])

        return _stream()


def test_mocked_llm_tool_call_side_channel_sse(client: TestClient, monkeypatch):
    fake = _ToolThenStream([_FakeToolCall(json.dumps({"skill_id": "nvr.series_single", "difficulty": 1}))])
    _fake_llm(monkeypatch, fake)
    sid = _new_session(client)

    res = _chat(client, session_id=sid, action="freeform", message="Give me an NVR series puzzle")
    assert res.status_code == 200
    events = _parse_sse(res.text)
    assert "question" in [e[0] for e in events]
    assert events[-1] == ("done", {"source": "llm"})

    pushed_q = next(payload for name, payload in events if name == "question")
    assert pushed_q["skill_id"] == "nvr.series_single"
    assert "answer" not in pushed_q
    assert _tokens(events) == "Look at the pattern!"

    # The tool result sent back to the model must not contain the answer either.
    tool_msg = next(m for m in fake.calls[1]["messages"] if m["role"] == "tool")
    tool_payload = json.loads(tool_msg["content"])
    assert "correct_answer" not in tool_payload and "distractors" not in tool_payload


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

    assert client.get("/api/does-not-exist").status_code == 404


def test_truncated_reasoning_model_hint_falls_back_cleanly(client: TestClient, monkeypatch):
    class _TruncatedCompletions:
        async def create(self, **kwargs):
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        finish_reason="length",
                        message=SimpleNamespace(content="Let", tool_calls=None),
                    )
                ]
            )

    _fake_llm(monkeypatch, _TruncatedCompletions())
    sid = _new_session(client)
    q = client.get(f"/api/sessions/{sid}/next").json()

    res = _chat(client, session_id=sid, question_id=q["id"], action="hint", hint_level=1)
    assert res.status_code == 200
    events = _parse_sse(res.text)
    full_text = _tokens(events)
    assert len(full_text) > 20
    assert full_text.startswith("Hint 1:")
    assert events[-1] == ("done", {"source": "deterministic_fallback"})


# ---------------------------------------------------------------- answer leaks (review items 1, 2)


def test_session_state_withholds_answer_for_wrong_learn_attempt(client: TestClient):
    sid = _new_session(client, subject_filter="maths")
    q = client.get(f"/api/sessions/{sid}/next").json()
    full_q = _full_question(client, q["id"])
    client.post(f"/api/sessions/{sid}/grade", json={"question_id": q["id"], "response": _wrong_response(full_q)})

    state = client.get(f"/api/sessions/{sid}").json()
    assert state["attempts"][0]["correct_answer"] is None
    assert state["attempts"][0]["question_snapshot"] is None

    ended = client.post(f"/api/sessions/{sid}/end").json()
    assert ended["attempts"][0]["correct_answer"] == full_q["answer"]


def test_learn_mode_reveals_after_three_wrong_tries_then_blocks_retries(client: TestClient):
    sid = _new_session(client, subject_filter="maths")
    q = client.get(f"/api/sessions/{sid}/next").json()
    full_q = _full_question(client, q["id"])
    wrong = _wrong_response(full_q)

    bodies = [
        client.post(f"/api/sessions/{sid}/grade", json={"question_id": q["id"], "response": wrong}).json()
        for _ in range(3)
    ]
    assert [b["can_retry"] for b in bodies] == [True, True, False]
    assert bodies[0]["correct_answer"] is None and bodies[1]["correct_answer"] is None
    assert bodies[2]["correct_answer"] == full_q["answer"]
    assert bodies[2]["explanation"] == full_q["explanation"]

    r4 = client.post(f"/api/sessions/{sid}/grade", json={"question_id": q["id"], "response": full_q["answer"]})
    assert r4.status_code == 409


def test_explain_mistake_requires_revealed_wrong_attempt(client: TestClient):
    sid = _new_session(client, subject_filter="maths")
    q = client.get(f"/api/sessions/{sid}/next").json()
    full_q = _full_question(client, q["id"])

    r = _chat(client, session_id=sid, question_id=q["id"], action="explain_mistake")
    assert r.status_code == 409
    assert full_q["explanation"] not in r.text

    client.post(f"/api/sessions/{sid}/grade", json={"question_id": q["id"], "response": _wrong_response(full_q)})
    r = _chat(client, session_id=sid, question_id=q["id"], action="explain_mistake")
    assert r.status_code == 409  # still has tries left in Learn mode

    client.post(f"/api/sessions/{sid}/end")
    r = _chat(client, session_id=sid, question_id=q["id"], action="explain_mistake")
    assert r.status_code == 200
    assert full_q["explanation"] in _tokens(_parse_sse(r.text))


def test_hint_ladder_unlocks_one_level_at_a_time(client: TestClient):
    sid = _new_session(client, subject_filter="maths")
    q = client.get(f"/api/sessions/{sid}/next").json()
    full_q = _full_question(client, q["id"])

    r = _chat(client, session_id=sid, question_id=q["id"], action="hint", hint_level=3)
    assert _tokens(_parse_sse(r.text)) == f"Hint 1: {full_q['hints'][0]}"
    r = _chat(client, session_id=sid, question_id=q["id"], action="hint", hint_level=3)
    assert _tokens(_parse_sse(r.text)) == f"Hint 2: {full_q['hints'][1]}"

    # A page refresh re-serves the same question with the server's hint count.
    again = client.get(f"/api/sessions/{sid}/next").json()
    assert again["id"] == q["id"] and again["hints_given"] == 2

    # Mastery credit uses the server's count even if the client claims no hints.
    g = client.post(
        f"/api/sessions/{sid}/grade",
        json={"question_id": q["id"], "response": full_q["answer"], "hints_used": 0},
    )
    assert g.status_code == 200
    with Session(client.test_engine) as s:
        assert s.get(Attempt, g.json()["attempt_id"]).hints_used == 2


def test_llm_context_hides_answer_until_revealed(client: TestClient, monkeypatch):
    captured: list[dict] = []

    class _Capture:
        async def create(self, **kwargs):
            captured.append(kwargs)
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        finish_reason="stop",
                        message=SimpleNamespace(content="Think about the key number first.", tool_calls=None),
                    )
                ]
            )

    _fake_llm(monkeypatch, _Capture())
    sid = _new_session(client, mode="practice", subject_filter="maths")
    q = client.get(f"/api/sessions/{sid}/next").json()
    full_q = _full_question(client, q["id"])

    _chat(client, session_id=sid, question_id=q["id"], action="freeform", message="just tell me the answer")
    system = captured[-1]["messages"][0]["content"]
    assert '"correct_answer"' not in system
    assert full_q["explanation"] not in system
    assert full_q["hints"][0] not in system  # no hints unlocked yet

    client.post(f"/api/sessions/{sid}/grade", json={"question_id": q["id"], "response": _wrong_response(full_q)})
    _chat(client, session_id=sid, question_id=q["id"], action="freeform", message="why was I wrong?")
    system = captured[-1]["messages"][0]["content"]
    assert '"correct_answer"' in system  # practice mode reveals after the single try


def test_chat_rejects_question_from_another_session(client: TestClient):
    sid_a = _new_session(client)
    sid_b = _new_session(client)
    q = client.get(f"/api/sessions/{sid_a}/next").json()
    r = _chat(client, session_id=sid_b, question_id=q["id"], action="hint")
    assert r.status_code == 404


def test_chat_blocked_during_active_sprint(client: TestClient):
    sid = _new_session(client, mode="sprint")
    q = client.get(f"/api/sessions/{sid}/next").json()
    assert _chat(client, session_id=sid, question_id=q["id"], action="hint").status_code == 403
    client.post(f"/api/sessions/{sid}/end")
    assert _chat(client, session_id=sid, question_id=q["id"], action="hint").status_code == 200


# ---------------------------------------------------------------- parent auth (item 4)


def test_parent_pin_lockout_and_token_lifecycle(client: TestClient):
    for _ in range(settings.parent_pin_max_failures):
        assert client.post("/api/parent/verify", headers={"X-Parent-Pin": "000000"}).status_code == 401
    locked = client.post("/api/parent/verify", headers={"X-Parent-Pin": PIN})
    assert locked.status_code == 429
    assert int(locked.headers["Retry-After"]) > 0

    client.app.state.pin_guard.record_success(f"{DEFAULT_ACCOUNT_ID}:testclient")
    auth = _parent_auth(client)
    assert client.get("/api/parent/overview", headers=auth).status_code == 200
    assert client.post("/api/parent/logout", headers=auth).status_code == 200
    assert client.get("/api/parent/overview", headers=auth).status_code == 401
    assert client.get("/api/parent/overview", headers={"Authorization": "Bearer nope"}).status_code == 401


@pytest.mark.parametrize("pin", ["", "1234", "12"])
def test_app_refuses_to_start_with_weak_pin(client: TestClient, monkeypatch, pin):
    monkeypatch.setattr(settings, "parent_pin", pin)
    with pytest.raises(RuntimeError, match="Refusing to start"), TestClient(create_app()):
        pass


# ---------------------------------------------------------------- abuse limits (items 5–8)


def test_chat_rate_limit(client: TestClient, monkeypatch):
    monkeypatch.setattr(settings, "chat_rate_limit_per_minute", 2)
    app = create_app()
    app.dependency_overrides = client.app.dependency_overrides
    with TestClient(app) as tc:
        assert tc.post("/api/auth/login", json={"password": PIN}).status_code == 200
        sid = _new_session(tc)
        codes = [_chat(tc, session_id=sid, action="freeform", message="hi").status_code for _ in range(3)]
    assert codes == [200, 200, 429]


@pytest.mark.parametrize("response", ["NaN", "sNaN", "Infinity", "-inf"])
def test_non_finite_numeric_answers_are_graded_wrong(client: TestClient, response):
    sid = _new_session(client, mode="practice", subject_filter="maths", target_count=50)
    for _ in range(60):
        q = client.get(f"/api/sessions/{sid}/next").json()
        if q["interaction"] == "numeric":
            break
        client.post(f"/api/sessions/{sid}/grade", json={"question_id": q["id"], "response": "x"})
    assert q["interaction"] == "numeric"
    r = client.post(f"/api/sessions/{sid}/grade", json={"question_id": q["id"], "response": response})
    assert r.status_code == 200
    assert r.json()["is_correct"] is False


def test_time_ms_is_clamped_and_text_fields_are_capped(client: TestClient):
    sid = _new_session(client)
    q = client.get(f"/api/sessions/{sid}/next").json()
    r = client.post(
        f"/api/sessions/{sid}/grade",
        json={"question_id": q["id"], "response": "A", "time_ms": 10**20},
    )
    assert r.status_code == 200
    with Session(client.test_engine) as s:
        assert s.get(Attempt, r.json()["attempt_id"]).time_ms == 60 * 60 * 1000

    q2 = client.get(f"/api/sessions/{sid}/next").json()
    too_long = client.post(f"/api/sessions/{sid}/grade", json={"question_id": q2["id"], "response": "x" * 201})
    assert too_long.status_code == 422
    assert _chat(client, session_id=sid, action="freeform", message="x" * 501).status_code == 422


# ---------------------------------------------------------------- session lifecycle (items 9–11)


def test_grading_after_session_end_is_rejected(client: TestClient):
    sid = _new_session(client)
    q = client.get(f"/api/sessions/{sid}/next").json()
    client.post(f"/api/sessions/{sid}/end")
    r = client.post(f"/api/sessions/{sid}/grade", json={"question_id": q["id"], "response": "A"})
    assert r.status_code == 409


def test_sprint_deadline_is_enforced_by_server(client: TestClient):
    sid = _new_session(client, mode="sprint")
    q = client.get(f"/api/sessions/{sid}/next").json()
    with Session(client.test_engine) as s:
        ps = s.get(PracticeSession, sid)
        ps.started_at = ps.started_at - timedelta(seconds=ps.timer_seconds + 60)
        s.commit()

    r = client.post(f"/api/sessions/{sid}/grade", json={"question_id": q["id"], "response": "A"})
    assert r.status_code == 409
    state = client.get(f"/api/sessions/{sid}").json()
    assert state["ended_at"] is not None
    assert state["remaining_seconds"] == 0


def test_next_stops_at_target_and_reserves_unanswered_question(client: TestClient):
    sid = _new_session(client, mode="practice", target_count=1)
    q1 = client.get(f"/api/sessions/{sid}/next").json()
    assert client.get(f"/api/sessions/{sid}/next").json()["id"] == q1["id"]

    client.post(f"/api/sessions/{sid}/grade", json={"question_id": q1["id"], "response": "A"})
    assert client.get(f"/api/sessions/{sid}/next").status_code == 409


def test_claim_first_grade_is_atomic(client: TestClient):
    from app.db.models import utc_now
    from app.routers.sessions import claim_first_grade

    sid = _new_session(client)
    q = client.get(f"/api/sessions/{sid}/next").json()
    with Session(client.test_engine) as s1, Session(client.test_engine) as s2:
        assert claim_first_grade(s1, q["id"], utc_now()) is True
        s1.commit()
        assert claim_first_grade(s2, q["id"], utc_now()) is False


# ---------------------------------------------------------------- LLM robustness (item 13)


def test_invalid_tool_call_arguments_do_not_crash(client: TestClient, monkeypatch):
    fake = _ToolThenStream(
        [
            _FakeToolCall("{not json", call_id="c1"),
            _FakeToolCall(json.dumps({"skill_id": "no.such.skill", "difficulty": 2}), call_id="c2"),
            _FakeToolCall(json.dumps({"difficulty": "hard"}), call_id="c3"),
            _FakeToolCall("{}", name="delete_everything", call_id="c4"),
        ]
    )
    _fake_llm(monkeypatch, fake)
    sid = _new_session(client)
    res = _chat(client, session_id=sid, action="freeform", message="new puzzle please")
    events = _parse_sse(res.text)
    assert "question" not in [e[0] for e in events]
    assert events[-1] == ("done", {"source": "llm"})
    tool_msgs = [m for m in fake.calls[1]["messages"] if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in tool_msgs] == ["c1", "c2", "c3", "c4"]
    assert all("error" in json.loads(m["content"]) for m in tool_msgs)


def test_llm_errors_are_not_leaked_or_garbled(client: TestClient, monkeypatch):
    class _Boom:
        async def create(self, **kwargs):
            raise RuntimeError("secret upstream detail https://internal.example/key=abc")

    _fake_llm(monkeypatch, _Boom())
    sid = _new_session(client)
    q = client.get(f"/api/sessions/{sid}/next").json()
    res = _chat(client, session_id=sid, question_id=q["id"], action="hint")
    assert "secret upstream" not in res.text
    events = _parse_sse(res.text)
    assert events[0][0] == "error"
    assert _tokens(events).startswith("Hint 1:")

    class _FailMidStream(_ToolThenStream):
        async def create(self, **kwargs):
            self.calls.append(kwargs)
            if len(self.calls) == 1:
                return SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content="", tool_calls=self.tool_calls))]
                )

            async def _stream():
                yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="Half a "))])
                raise RuntimeError("connection reset")

            return _stream()

    _fake_llm(monkeypatch, _FailMidStream([_FakeToolCall("{}", name="unknown")]))
    res = _chat(client, session_id=sid, action="freeform", message="hello")
    events = _parse_sse(res.text)
    assert _tokens(events) == "Half a "
    assert events[-1] == ("done", {"source": "llm_partial"})


# ---------------------------------------------------------------- hardening (items 15–17)


def test_security_headers_present(client: TestClient):
    for path in ("/", "/api/health"):
        r = client.get(path)
        assert "default-src 'self'" in r.headers["Content-Security-Policy"]
        assert r.headers["X-Content-Type-Options"] == "nosniff"
        assert r.headers["X-Frame-Options"] == "DENY"
    assert "access-control-allow-origin" not in client.get(
        "/api/health", headers={"Origin": "http://localhost:5173"}
    ).headers


def test_startup_migrates_database_to_latest_schema(client: TestClient):
    cols = {c["name"] for c in inspect(client.test_engine).get_columns("pending_questions")}
    assert "hints_given" in cols
    sess_cols = {c["name"] for c in inspect(client.test_engine).get_columns("sessions")}
    assert "skill_filter" in sess_cols
    assert "preset" in sess_cols
    assert inspect(client.test_engine).has_table("alembic_version")


def test_mtc_sprint_preset_and_single_skill_no_repeat_session(client: TestClient):
    # 1. MTC preset: a 25-item Sprint of multiplication facts from the 2–12 tables
    mtc = client.post(
        "/api/sessions",
        json={"mode": "sprint", "year_band": "Y4", "subject_filter": "maths", "preset": "mtc"},
    )
    assert mtc.status_code == 200
    mtc_body = mtc.json()
    assert mtc_body["mode"] == "sprint"
    assert mtc_body["preset"] == "mtc"
    assert mtc_body["target_count"] == 25
    assert mtc_body["timer_seconds"] == 25 * (6 + 3) + 30
    assert mtc_body["skill_filter"] == "maths.times_tables_inverse"
    sid = mtc_body["id"]
    facts: set[tuple[int, int]] = set()
    for i in range(25):
        q_mtc = client.get(f"/api/sessions/{sid}/next").json()
        assert q_mtc["skill_id"] == "maths.times_tables_inverse"
        m = re.fullmatch(r"(\d+) × (\d+) =", q_mtc["prompt"][0]["content"])
        assert m, q_mtc["prompt"]
        a, b = int(m.group(1)), int(m.group(2))
        assert 2 <= a <= 12 and 2 <= b <= 12
        assert (a, b) not in facts
        facts.add((a, b))
        if i == 0:
            # An answer that arrives after the 6 second limit (plus grace) is marked wrong.
            with Session(client.test_engine) as db:
                pq = db.get(PendingQuestion, q_mtc["id"])
                pq.created_at = pq.created_at - timedelta(seconds=10)
                db.add(pq)
                db.commit()
            late = client.post(
                f"/api/sessions/{sid}/grade",
                json={"question_id": q_mtc["id"], "response": str(a * b), "time_ms": 10_000},
            ).json()
            assert late["is_correct"] is False
            assert late["distractor_tag"] == "mtc_time_out"
            continue
        if i == 1:
            # The client auto-submits a blank answer when the 6 seconds run out.
            blank = client.post(
                f"/api/sessions/{sid}/grade",
                json={"question_id": q_mtc["id"], "response": "", "time_ms": 6_000},
            ).json()
            assert blank["is_correct"] is False
            assert blank["distractor_tag"] == "mtc_time_out"
            continue
        on_time = client.post(
            f"/api/sessions/{sid}/grade",
            json={"question_id": q_mtc["id"], "response": str(a * b), "time_ms": 2_000},
        ).json()
        assert on_time["is_correct"] is True

    # 2. Single-skill 30-question session on synonyms_antonyms produces 30 unique items
    s = client.post(
        "/api/sessions",
        json={
            "mode": "practice",
            "year_band": "Y4",
            "subject_filter": "english",
            "skill_filter": "english.synonyms_antonyms",
            "target_count": 30,
        },
    ).json()
    seen_item_keys: set[str] = set()
    for _ in range(30):
        q = client.get(f"/api/sessions/{s['id']}/next").json()
        assert q["skill_id"] == "english.synonyms_antonyms"
        item_key = q["metadata"]["item_key"]
        assert item_key not in seen_item_keys
        seen_item_keys.add(item_key)
        g = client.post(
            f"/api/sessions/{s['id']}/grade",
            json={"question_id": q["id"], "response": "A", "hints_used": 0, "time_ms": 500},
        )
        assert g.status_code == 200
    assert len(seen_item_keys) == 30


def test_legacy_create_all_database_is_stamped_and_upgraded(tmp_path):
    from alembic.command import check
    from sqlalchemy import text

    from app.db.database import _alembic_config, run_migrations

    url = f"sqlite:///{tmp_path / 'legacy.db'}"
    eng = create_db_engine(url)
    with eng.begin() as conn:  # the 0001 schema as the old create_all startup left it
        conn.execute(text("CREATE TABLE sessions (id TEXT PRIMARY KEY)"))
        conn.execute(
            text(
                "CREATE TABLE pending_questions (question_id TEXT PRIMARY KEY, session_id TEXT, "
                "skill_id TEXT, question_json TEXT, created_at DATETIME, graded_at DATETIME)"
            )
        )
    run_migrations(url)
    cols = {c["name"] for c in inspect(eng).get_columns("pending_questions")}
    assert "hints_given" in cols

    fresh = f"sqlite:///{tmp_path / 'fresh.db'}"
    run_migrations(fresh)
    check(_alembic_config(fresh))  # raises if the models and migrations disagree


def test_app_login_gate_lockout_separate_credentials_and_logout(client: TestClient, monkeypatch):
    # Clear the authenticated cookie to test anonymous access
    client.cookies.clear()
    assert client.get("/api/health").status_code == 200
    status = client.get("/api/auth/status").json()
    assert status["authenticated"] is False
    assert status["username_required"] is False
    assert status["account"] is None

    # All protected API routes must reject unauthenticated callers with 401 + security headers
    for method, path in (
        ("GET", "/api/skills"),
        ("GET", "/api/settings"),
        ("POST", "/api/sessions"),
        ("POST", "/api/chat"),
        ("POST", "/api/parent/verify"),
    ):
        r = client.request(method, path, json={})
        assert r.status_code == 401, (path, r.status_code)
        assert r.json()["detail"] == "Authentication required."
        assert r.headers["X-Frame-Options"] == "DENY"

    # Separate APP_PASSWORD + APP_USERNAME overrides PARENT_PIN fallback on startup seed
    monkeypatch.setattr(settings, "app_username", "family")
    monkeypatch.setattr(settings, "app_password", "spark-9942")
    with Session(client.test_engine) as s:
        seed_database(s)
    assert client.get("/api/auth/status").json()["username_required"] is True

    # Parent PIN no longer unlocks app login when APP_PASSWORD is set
    assert client.post("/api/auth/login", json={"username": "family", "password": PIN}).status_code == 401
    # Wrong username fails
    assert client.post("/api/auth/login", json={"username": "other", "password": "spark-9942"}).status_code == 401

    # 4 more wrong attempts for this username hit the 5-failure lockout
    for _ in range(4):
        assert client.post("/api/auth/login", json={"username": "family", "password": "wrong"}).status_code == 401
    locked = client.post("/api/auth/login", json={"username": "family", "password": "spark-9942"})
    assert locked.status_code == 429
    assert int(locked.headers["Retry-After"]) >= 1

    # Reset lockout and verify successful login + cookie + logout
    client.app.state.app_login_guard.record_success("testclient", "family")
    ok = client.post("/api/auth/login", json={"username": "family", "password": "spark-9942"})
    assert ok.status_code == 200
    assert ok.json()["authenticated"] is True
    assert client.get("/api/auth/status").json()["authenticated"] is True
    assert client.get("/api/skills").status_code == 200

    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/status").json()["authenticated"] is False
    assert client.get("/api/skills").status_code == 401


@pytest.mark.parametrize("bad_pass", ["1234", "password", "ab"])
def test_app_refuses_to_start_with_weak_app_password(tmp_path, monkeypatch, bad_pass):
    db_url = f"sqlite:///{tmp_path / 'weak_pass.db'}"
    monkeypatch.setattr(settings, "parent_pin", PIN)
    monkeypatch.setattr(settings, "app_password", bad_pass)
    monkeypatch.setattr(settings, "database_url", db_url)
    monkeypatch.setattr(app_main, "engine", create_db_engine(db_url))

    with pytest.raises(RuntimeError, match="APP_PASSWORD"):
        with TestClient(create_app()):
            pass


def test_app_allows_three_character_app_password(tmp_path, monkeypatch):
    db_url = f"sqlite:///{tmp_path / 'three_char_pass.db'}"
    eng = create_db_engine(db_url)
    monkeypatch.setattr(settings, "parent_pin", PIN)
    monkeypatch.setattr(settings, "app_username", "")
    monkeypatch.setattr(settings, "app_password", "fox")
    monkeypatch.setattr(settings, "database_url", db_url)
    monkeypatch.setattr(app_main, "engine", eng)

    app = create_app()

    def _override_session():
        with Session(eng) as s:
            yield s

    app.dependency_overrides[get_session] = _override_session
    with TestClient(app) as tc:
        assert tc.post("/api/auth/login", json={"password": "fox"}).status_code == 200
        assert tc.get("/api/auth/status").json()["authenticated"] is True
