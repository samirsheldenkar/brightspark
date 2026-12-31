"""Regression tests for the multi-family security review fixes."""

import json

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select
from starlette.requests import Request

import app.main as app_main
import app.routers.auth as auth_router
from app.config import settings
from app.db.database import create_db_engine, get_session
from app.db.models import Account, Invite, PendingQuestion
from app.db.seed import seed_database
from app.main import create_app
from app.security import client_key, request_is_https

ADMIN_PIN = "468213"
ADMIN_EMAIL = "owner@brightspark.test"
ADMIN_PASS = "owner-secret-pass"
FAMILY_PASS = "family-pass-123"
FAMILY_PIN = "739152"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    db_url = f"sqlite:///{tmp_path / 'fixes.db'}"
    eng = create_db_engine(db_url)
    monkeypatch.setattr(settings, "llm_api_key", "")
    monkeypatch.setattr(settings, "parent_pin", ADMIN_PIN)
    monkeypatch.setattr(settings, "admin_email", ADMIN_EMAIL)
    monkeypatch.setattr(settings, "app_password", ADMIN_PASS)
    monkeypatch.setattr(settings, "database_url", db_url)
    monkeypatch.setattr(app_main, "engine", eng)
    return eng


def _app(eng):
    app = create_app()

    def _s():
        with Session(eng) as s:
            yield s

    app.dependency_overrides[get_session] = _s
    return app


def _admin_login(tc):
    r = tc.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASS})
    assert r.status_code == 200, r.text


def _bearer(tc, pin):
    r = tc.post("/api/parent/verify", headers={"X-Parent-Pin": pin})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _invite(tc, max_uses=5):
    r = tc.post("/api/parent/invites", headers=_bearer(tc, ADMIN_PIN), json={"max_uses": max_uses})
    assert r.status_code == 200, r.text
    return r.json()["code"]


def _register(tc, code, email):
    return tc.post(
        "/api/auth/register",
        json={
            "invite_code": code,
            "email": email,
            "display_name": "Family",
            "password": FAMILY_PASS,
            "parent_pin": FAMILY_PIN,
            "learner_name": "Kid",
        },
    )


def _request(peer: str, headers: dict[str, str], scheme: str = "http") -> Request:
    return Request(
        {
            "type": "http",
            "scheme": scheme,
            "method": "GET",
            "path": "/",
            "query_string": b"",
            "client": (peer, 1234),
            "server": ("app", 80),
            "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
        }
    )


def test_one_users_failures_do_not_lock_out_another_family(env):
    app = _app(env)
    with TestClient(app) as admin, TestClient(app) as attacker, TestClient(app) as victim:
        _admin_login(admin)
        assert _register(victim, _invite(admin), "victim@example.com").status_code == 200
        victim.post("/api/auth/logout")
        for _ in range(5):
            attacker.post("/api/auth/login", json={"email": "nobody@example.com", "password": "x"})
        assert attacker.post(
            "/api/auth/login", json={"email": "nobody@example.com", "password": "x"}
        ).status_code == 429
        ok = victim.post(
            "/api/auth/login", json={"email": "victim@example.com", "password": FAMILY_PASS}
        )
        assert ok.status_code == 200, ok.text


def test_one_ip_spraying_many_emails_is_capped(env, monkeypatch):
    monkeypatch.setattr(settings, "app_login_ip_max_failures", 6)
    app = _app(env)
    with TestClient(app) as tc:
        for i in range(6):
            assert tc.post(
                "/api/auth/login", json={"email": f"guess{i}@example.com", "password": "x"}
            ).status_code == 401
        assert tc.post(
            "/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASS}
        ).status_code == 429


def test_unknown_email_still_runs_a_password_hash(env, monkeypatch):
    calls = []
    monkeypatch.setattr(auth_router, "burn_secret_check", lambda pw: calls.append(pw))
    app = _app(env)
    with TestClient(app) as tc:
        tc.post("/api/auth/login", json={"email": "ghost@example.com", "password": "guess"})
    assert calls == ["guess"]


def test_client_key_only_trusts_forwarded_for_from_configured_proxies(monkeypatch):
    xff = {"X-Forwarded-For": "198.51.100.7, 203.0.113.9"}
    assert client_key(_request("10.0.0.2", xff)) == "10.0.0.2"
    monkeypatch.setattr(settings, "trusted_proxies", "10.0.0.0/8")
    assert client_key(_request("10.0.0.2", xff)) == "203.0.113.9"
    # A client-supplied hop to the left of the real client is ignored.
    assert client_key(_request("10.0.0.2", {"X-Forwarded-For": "1.2.3.4, 10.0.0.9"})) == "1.2.3.4"
    assert client_key(_request("192.0.2.1", xff)) == "192.0.2.1"


def test_cookie_secure_flag_can_be_forced(monkeypatch):
    plain = _request("127.0.0.1", {})
    assert request_is_https(plain) is False
    monkeypatch.setattr(settings, "session_cookie_secure", True)
    assert request_is_https(plain) is True
    monkeypatch.setattr(settings, "session_cookie_secure", None)
    monkeypatch.setattr(settings, "trusted_proxies", "10.0.0.0/8")
    proto = {"X-Forwarded-Proto": "https"}
    assert request_is_https(_request("10.0.0.2", proto)) is True
    assert request_is_https(_request("192.0.2.1", proto)) is False


def test_app_logout_ends_the_parent_session(env):
    app = _app(env)
    with TestClient(app) as tc:
        _admin_login(tc)
        headers = _bearer(tc, ADMIN_PIN)
        assert tc.get("/api/parent/overview", headers=headers).status_code == 200
        tc.post("/api/auth/logout")
        _admin_login(tc)
        assert tc.get("/api/parent/overview", headers=headers).status_code == 401


def test_parent_token_is_bound_to_the_app_session_that_unlocked_it(env):
    app = _app(env)
    with TestClient(app) as a, TestClient(app) as b:
        _admin_login(a)
        _admin_login(b)
        headers = _bearer(a, ADMIN_PIN)
        assert a.get("/api/parent/overview", headers=headers).status_code == 200
        assert b.get("/api/parent/overview", headers=headers).status_code == 401


def test_concurrent_duplicate_email_registration_returns_409(env, monkeypatch):
    app = _app(env)
    real_update = auth_router.update

    def racing_update(*args, **kwargs):
        # Another request registers the same email after this one's duplicate check.
        with Session(env) as other:
            other.add(Account(id="racer", email="race@example.com", password_hash="x"))
            other.commit()
        return real_update(*args, **kwargs)

    with TestClient(app) as admin, TestClient(app) as fam:
        _admin_login(admin)
        code = _invite(admin, max_uses=1)
        monkeypatch.setattr(auth_router, "update", racing_update)
        r = _register(fam, code, "race@example.com")
        assert r.status_code == 409, r.text
    with Session(env) as s:
        assert s.get(Invite, code).uses_count == 0


def test_invites_require_admin_email_and_separate_app_password(env, monkeypatch):
    app = _app(env)
    with TestClient(app) as tc:
        _admin_login(tc)
        headers = _bearer(tc, ADMIN_PIN)
        monkeypatch.setattr(settings, "admin_email", "")
        r = tc.post("/api/parent/invites", headers=headers, json={})
        assert r.status_code == 409 and "ADMIN_EMAIL" in r.json()["detail"]
        monkeypatch.setattr(settings, "admin_email", ADMIN_EMAIL)
        monkeypatch.setattr(settings, "app_password", ADMIN_PIN)
        r = tc.post("/api/parent/invites", headers=headers, json={})
        assert r.status_code == 409 and "APP_PASSWORD" in r.json()["detail"]


@pytest.mark.parametrize("app_password", ["", ADMIN_PIN])
def test_startup_refused_when_families_exist_without_separate_password(env, monkeypatch, app_password):
    with TestClient(_app(env)) as admin, TestClient(_app(env)) as fam:
        _admin_login(admin)
        assert _register(fam, _invite(admin), "fam@example.com").status_code == 200
    monkeypatch.setattr(settings, "app_password", app_password)
    with pytest.raises(RuntimeError, match="APP_PASSWORD"), TestClient(_app(env)):
        pass


def test_single_family_install_still_starts_without_app_password(env, monkeypatch):
    monkeypatch.setattr(settings, "app_password", "")
    monkeypatch.setattr(settings, "admin_email", "")
    with TestClient(_app(env)) as tc:
        assert tc.post("/api/auth/login", json={"password": ADMIN_PIN}).status_code == 200


def test_family_can_change_password_and_other_sessions_end(env):
    app = _app(env)
    with TestClient(app) as admin, TestClient(app) as fam, TestClient(app) as other_device:
        _admin_login(admin)
        assert _register(fam, _invite(admin), "fam@example.com").status_code == 200
        assert other_device.post(
            "/api/auth/login", json={"email": "fam@example.com", "password": FAMILY_PASS}
        ).status_code == 200
        headers = _bearer(fam, FAMILY_PIN)

        wrong = fam.post(
            "/api/parent/account/password",
            headers=headers,
            json={"current_password": "nope", "new_password": "brand-new-pass"},
        )
        assert wrong.status_code == 400 and "current password" in wrong.json()["detail"]
        weak = fam.post(
            "/api/parent/account/password",
            headers=headers,
            json={"current_password": FAMILY_PASS, "new_password": "password"},
        )
        assert weak.status_code == 400

        ok = fam.post(
            "/api/parent/account/password",
            headers=headers,
            json={"current_password": FAMILY_PASS, "new_password": "brand-new-pass"},
        )
        assert ok.status_code == 200, ok.text
        assert fam.get("/api/skills").status_code == 200
        assert fam.get("/api/parent/overview", headers=headers).status_code == 200
        assert other_device.get("/api/skills").status_code == 401

        fam.post("/api/auth/logout")
        assert fam.post(
            "/api/auth/login", json={"email": "fam@example.com", "password": FAMILY_PASS}
        ).status_code == 401
        assert fam.post(
            "/api/auth/login", json={"email": "fam@example.com", "password": "brand-new-pass"}
        ).status_code == 200


def test_family_can_change_pin_and_other_parent_sessions_end(env):
    app = _app(env)
    with TestClient(app) as admin, TestClient(app) as fam, TestClient(app) as other_device:
        _admin_login(admin)
        assert _register(fam, _invite(admin), "fam@example.com").status_code == 200
        other_device.post("/api/auth/login", json={"email": "fam@example.com", "password": FAMILY_PASS})
        other_headers = _bearer(other_device, FAMILY_PIN)
        headers = _bearer(fam, FAMILY_PIN)

        assert fam.post(
            "/api/parent/account/pin", headers=headers, json={"current_pin": "0000", "new_pin": "582914"}
        ).status_code == 400
        assert fam.post(
            "/api/parent/account/pin", headers=headers, json={"current_pin": FAMILY_PIN, "new_pin": "1234"}
        ).status_code == 400
        ok = fam.post(
            "/api/parent/account/pin",
            headers=headers,
            json={"current_pin": FAMILY_PIN, "new_pin": "582914"},
        )
        assert ok.status_code == 200, ok.text
        assert fam.get("/api/parent/overview", headers=headers).status_code == 200
        assert other_device.get("/api/parent/overview", headers=other_headers).status_code == 401
        assert other_device.get("/api/skills").status_code == 200
        assert fam.post("/api/parent/verify", headers={"X-Parent-Pin": FAMILY_PIN}).status_code == 401
        assert fam.post("/api/parent/verify", headers={"X-Parent-Pin": "582914"}).status_code == 200


def test_admin_credentials_cannot_be_changed_in_app(env):
    with TestClient(_app(env)) as tc:
        _admin_login(tc)
        headers = _bearer(tc, ADMIN_PIN)
        r = tc.post(
            "/api/parent/account/password",
            headers=headers,
            json={"current_password": ADMIN_PASS, "new_password": "another-pass"},
        )
        assert r.status_code == 403
        r = tc.post(
            "/api/parent/account/pin", headers=headers, json={"current_pin": ADMIN_PIN, "new_pin": "582914"}
        )
        assert r.status_code == 403


def test_learner_cannot_act_on_a_siblings_session(env):
    app = _app(env)
    with TestClient(app) as tc:
        _admin_login(tc)
        headers = _bearer(tc, ADMIN_PIN)
        first = tc.get("/api/learners").json()[0]["id"]
        sibling = tc.post("/api/parent/learners", headers=headers, json={"name": "Leo"}).json()["id"]

        sid = tc.post(
            "/api/sessions",
            json={"mode": "learn", "year_band": "Y4", "subject_filter": "maths", "target_count": 3},
        ).json()["id"]
        q = tc.get(f"/api/sessions/{sid}/next").json()
        with Session(env) as s:
            answer = json.loads(s.get(PendingQuestion, q["id"]).question_json)["answer"]

        assert tc.post("/api/learners/select", json={"learner_id": sibling}).status_code == 200
        assert tc.get(f"/api/sessions/{sid}").status_code == 404
        assert tc.get(f"/api/sessions/{sid}/next").status_code == 404
        assert tc.post(
            f"/api/sessions/{sid}/grade", json={"question_id": q["id"], "response": answer}
        ).status_code == 404
        assert tc.post(f"/api/sessions/{sid}/end").status_code == 404
        assert tc.post(
            "/api/chat", json={"session_id": sid, "question_id": q["id"], "action": "hint"}
        ).status_code == 404

        assert tc.post("/api/learners/select", json={"learner_id": first}).status_code == 200
        assert tc.post(
            f"/api/sessions/{sid}/grade", json={"question_id": q["id"], "response": answer}
        ).status_code == 200


def test_changing_env_credentials_signs_out_admin_sessions(env, monkeypatch):
    app = _app(env)
    with TestClient(app) as tc:
        _admin_login(tc)
        headers = _bearer(tc, ADMIN_PIN)
        monkeypatch.setattr(settings, "parent_pin", "582914")
        with Session(env) as s:
            seed_database(s)
        assert tc.get("/api/parent/overview", headers=headers).status_code == 401
        assert tc.get("/api/skills").status_code == 200

        monkeypatch.setattr(settings, "app_password", "rotated-pass-1")
        with Session(env) as s:
            seed_database(s)
        assert tc.get("/api/skills").status_code == 401


def test_admin_email_conflict_is_logged(env, monkeypatch, caplog):
    with TestClient(_app(env)) as admin, TestClient(_app(env)) as fam:
        _admin_login(admin)
        assert _register(fam, _invite(admin), "fam@example.com").status_code == 200
    monkeypatch.setattr(settings, "admin_email", "fam@example.com")
    with Session(env) as s:
        seed_database(s)
        admin_acc = s.exec(select(Account).where(Account.is_admin == True)).one()
        assert admin_acc.email == ADMIN_EMAIL
    assert "already belongs to another family" in caplog.text
