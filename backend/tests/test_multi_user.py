"""Stage 1 multi-family beta tests: accounts, invites, multi-child profiles, IDOR isolation,
persistent DB sessions across restarts, and lossless 0004 -> 0005 legacy DB migration."""

import json
from datetime import timedelta

import pytest
from alembic import command as alembic_command
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlmodel import Session, select

import app.main as app_main
from app.config import settings
from app.db.database import _alembic_config, create_db_engine, get_session, run_migrations
from app.db.models import (
    Account,
    Attempt,
    Invite,
    Learner,
    PendingQuestion,
    PracticeSession,
    SkillMastery,
    utc_now,
)
from app.db.seed import DEFAULT_ACCOUNT_ID, DEFAULT_LEARNER_ID, seed_database
from app.main import create_app

ADMIN_PIN = "468213"
ADMIN_EMAIL = "owner@brightspark.test"
ADMIN_PASS = "owner-secret-pass"


def _make_app_for_engine(test_engine):
    app = create_app()

    def _override_session():
        with Session(test_engine) as s:
            yield s

    app.dependency_overrides[get_session] = _override_session
    return app


@pytest.fixture()
def multi_env(tmp_path, monkeypatch):
    db_url = f"sqlite:///{tmp_path / 'multi_beta.db'}"
    eng = create_db_engine(db_url)
    monkeypatch.setattr(settings, "llm_api_key", "")
    monkeypatch.setattr(settings, "parent_pin", ADMIN_PIN)
    monkeypatch.setattr(settings, "admin_email", ADMIN_EMAIL)
    monkeypatch.setattr(settings, "app_username", "")
    monkeypatch.setattr(settings, "app_password", ADMIN_PASS)
    monkeypatch.setattr(settings, "database_url", db_url)
    monkeypatch.setattr(app_main, "engine", eng)
    return db_url, eng


def _parent_bearer(tc: TestClient, pin: str) -> dict[str, str]:
    r = tc.post("/api/parent/verify", headers={"X-Parent-Pin": pin})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _register_family(
    tc: TestClient,
    invite_code: str,
    email: str,
    password: str = "family-pass-123",
    pin: str = "739152",
    learner_name: str = "Maya",
):
    return tc.post(
        "/api/auth/register",
        json={
            "invite_code": invite_code,
            "email": email,
            "display_name": "Patel Family",
            "password": password,
            "parent_pin": pin,
            "learner_name": learner_name,
            "avatar_color": "emerald",
        },
    )


def test_invite_registration_lifecycle_and_admin_guards(multi_env):
    _, eng = multi_env
    app = _make_app_for_engine(eng)
    with TestClient(app) as admin_tc, TestClient(app) as fam_b_tc, TestClient(app) as fam_c_tc:
        # Admin logs in & verifies PIN
        assert admin_tc.post(
            "/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASS}
        ).status_code == 200
        admin_auth = _parent_bearer(admin_tc, ADMIN_PIN)

        # Create single-use invite + expired invite + revocable invite
        inv1 = admin_tc.post(
            "/api/parent/invites",
            headers=admin_auth,
            json={"note": "Patel family", "max_uses": 1, "expires_days": 14},
        )
        assert inv1.status_code == 200, inv1.text
        code1 = inv1.json()["code"]
        assert code1.startswith("SPARK-")
        assert inv1.json()["is_active"] is True

        inv_rev = admin_tc.post(
            "/api/parent/invites", headers=admin_auth, json={"note": "Revoke me", "max_uses": 1}
        ).json()["code"]
        assert admin_tc.delete(f"/api/parent/invites/{inv_rev}", headers=admin_auth).status_code == 200

        inv_exp = admin_tc.post(
            "/api/parent/invites", headers=admin_auth, json={"note": "Expired", "max_uses": 1}
        ).json()["code"]
        with Session(eng) as s:
            row = s.get(Invite, inv_exp)
            row.expires_at = utc_now() - timedelta(minutes=5)
            s.commit()

        # Revoked and expired invites fail registration
        assert _register_family(fam_b_tc, inv_rev, "rev@example.com").status_code == 400
        assert _register_family(fam_b_tc, inv_exp, "exp@example.com").status_code == 400

        # Valid invite succeeds & auto-logs Family B in
        reg = _register_family(fam_b_tc, code1, "patel@example.com")
        assert reg.status_code == 200, reg.text
        body = reg.json()
        assert body["authenticated"] is True
        assert body["account"]["email"] == "patel@example.com"
        assert body["account"]["is_admin"] is False
        assert len(body["learners"]) == 1
        assert body["learners"][0]["name"] == "Maya"

        # Single-use invite cannot be reused
        reuse = _register_family(fam_c_tc, code1, "other@example.com")
        assert reuse.status_code == 400

        # Duplicate email rejected with 409 even with a fresh invite
        code2 = admin_tc.post(
            "/api/parent/invites", headers=admin_auth, json={"max_uses": 2}
        ).json()["code"]
        dup = _register_family(fam_c_tc, code2, "PATEL@example.com")
        assert dup.status_code == 409

        # Non-admin Family B cannot list, create, or delete invite codes (403)
        fam_b_auth = _parent_bearer(fam_b_tc, "739152")
        assert fam_b_tc.get("/api/parent/invites", headers=fam_b_auth).status_code == 403
        assert fam_b_tc.post("/api/parent/invites", headers=fam_b_auth, json={}).status_code == 403
        assert fam_b_tc.delete(f"/api/parent/invites/{code2}", headers=fam_b_auth).status_code == 403

        # Now that >1 account exists, username_required is True and password-only login fails
        fam_c_tc.cookies.clear()
        assert fam_c_tc.get("/api/auth/status").json()["username_required"] is True
        assert fam_c_tc.post("/api/auth/login", json={"password": ADMIN_PASS}).status_code == 401
        assert fam_c_tc.post(
            "/api/auth/login", json={"email": "patel@example.com", "password": "family-pass-123"}
        ).status_code == 200


def test_multi_child_profiles_isolated_mastery_and_cascade_delete(multi_env):
    _, eng = multi_env
    app = _make_app_for_engine(eng)
    with TestClient(app) as tc:
        assert tc.post(
            "/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASS}
        ).status_code == 200
        auth = _parent_bearer(tc, ADMIN_PIN)

        # Rename default learner to "Sam" and create sibling "Leo"
        learners = tc.get("/api/learners").json()
        assert len(learners) == 1
        sam_id = learners[0]["id"]
        renamed = tc.patch(
            f"/api/parent/learners/{sam_id}",
            headers=auth,
            json={"name": "Sam", "avatar_color": "amber"},
        )
        assert renamed.status_code == 200
        assert renamed.json()["name"] == "Sam"

        leo = tc.post(
            "/api/parent/learners",
            headers=auth,
            json={"name": "Leo", "avatar_color": "violet", "difficulty_cap": 2, "daily_target": 20},
        )
        assert leo.status_code == 200, leo.text
        leo_id = leo.json()["id"]

        # Practice 1 question as Sam (correctly)
        assert tc.post("/api/learners/select", json={"learner_id": sam_id}).status_code == 200
        sam_sid = tc.post(
            "/api/sessions",
            json={"mode": "practice", "year_band": "Y4", "subject_filter": "maths", "target_count": 3},
        ).json()["id"]
        q = tc.get(f"/api/sessions/{sam_sid}/next").json()
        with Session(eng) as s:
            ans = json.loads(s.get(PendingQuestion, q["id"]).question_json)["answer"]
        g = tc.post(
            f"/api/sessions/{sam_sid}/grade",
            json={"question_id": q["id"], "response": ans, "time_ms": 1500},
        )
        assert g.status_code == 200 and g.json()["is_correct"] is True
        sam_skill = q["skill_id"]

        # Switch to Leo and confirm Leo has 0 attempts and untouched baseline mastery (0.30)
        assert tc.post("/api/learners/select", json={"learner_id": leo_id}).status_code == 200
        assert tc.get("/api/settings").json()["difficulty_cap"] == 2
        leo_skills = {sk["id"]: sk for sk in tc.get("/api/skills").json()}
        assert leo_skills[sam_skill]["attempts_count"] == 0
        assert leo_skills[sam_skill]["mastery_score"] == 0.30

        # Parent overview?learner_id=... scopes independently per child
        ov_sam = tc.get(f"/api/parent/overview?learner_id={sam_id}", headers=auth).json()
        ov_leo = tc.get(f"/api/parent/overview?learner_id={leo_id}", headers=auth).json()
        assert ov_sam["active_learner"]["name"] == "Sam"
        assert len(ov_sam["recent_attempts"]) == 1
        assert ov_leo["active_learner"]["name"] == "Leo"
        assert len(ov_leo["recent_attempts"]) == 0

        # Practice as Leo, then delete Leo and confirm cascade + Sam intact
        leo_sid = tc.post(
            "/api/sessions",
            json={"mode": "practice", "year_band": "Y4", "subject_filter": "vr", "target_count": 2},
        ).json()["id"]
        lq = tc.get(f"/api/sessions/{leo_sid}/next").json()
        tc.post(f"/api/sessions/{leo_sid}/grade", json={"question_id": lq["id"], "response": "A"})

        del_res = tc.delete(f"/api/parent/learners/{leo_id}", headers=auth)
        assert del_res.status_code == 200
        assert del_res.json()["fallback_learner_id"] == sam_id

        # Active session automatically switched back to Sam; Leo's rows are gone
        assert tc.get("/api/auth/status").json()["active_learner_id"] == sam_id
        with Session(eng) as s:
            assert s.get(Learner, leo_id) is None
            assert s.get(PracticeSession, leo_sid) is None
            assert list(s.exec(select(SkillMastery).where(SkillMastery.learner_id == leo_id)).all()) == []
            assert s.get(PracticeSession, sam_sid) is not None

        # Cannot delete the last remaining learner profile
        assert tc.delete(f"/api/parent/learners/{sam_id}", headers=auth).status_code == 400


def test_cross_tenant_idor_isolation(multi_env):
    _, eng = multi_env
    app = _make_app_for_engine(eng)
    with TestClient(app) as fam_a, TestClient(app) as fam_b:
        # Family A signs in, creates a session & attempt, and generates an invite for Family B
        assert fam_a.post(
            "/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASS}
        ).status_code == 200
        auth_a = _parent_bearer(fam_a, ADMIN_PIN)
        learner_a = fam_a.get("/api/learners").json()[0]["id"]

        sid_a = fam_a.post(
            "/api/sessions",
            json={"mode": "learn", "year_band": "Y4", "subject_filter": "maths", "target_count": 3},
        ).json()["id"]
        q_a = fam_a.get(f"/api/sessions/{sid_a}/next").json()
        attempt_a = fam_a.post(
            f"/api/sessions/{sid_a}/grade",
            json={"question_id": q_a["id"], "response": "999999", "time_ms": 1200},
        ).json()["attempt_id"]

        invite_code = fam_a.post(
            "/api/parent/invites", headers=auth_a, json={"max_uses": 1}
        ).json()["code"]

        # Family B registers and unlocks its own Parent Dashboard
        assert _register_family(fam_b, invite_code, "b@example.com", pin="847291").status_code == 200
        auth_b = _parent_bearer(fam_b, "847291")

        # Every attempt by Family B to access Family A's resources MUST return 404
        assert fam_b.get(f"/api/sessions/{sid_a}").status_code == 404
        assert fam_b.get(f"/api/sessions/{sid_a}/next").status_code == 404
        assert (
            fam_b.post(
                f"/api/sessions/{sid_a}/grade",
                json={"question_id": q_a["id"], "response": "A"},
            ).status_code
            == 404
        )
        assert fam_b.post(f"/api/sessions/{sid_a}/end").status_code == 404
        assert (
            fam_b.post(
                "/api/chat",
                json={"session_id": sid_a, "question_id": q_a["id"], "action": "hint"},
            ).status_code
            == 404
        )
        assert fam_b.post("/api/learners/select", json={"learner_id": learner_a}).status_code == 404
        assert (
            fam_b.get(f"/api/parent/overview?learner_id={learner_a}", headers=auth_b).status_code
            == 404
        )
        assert fam_b.get(f"/api/parent/attempts/{attempt_a}", headers=auth_b).status_code == 404
        assert (
            fam_b.patch(
                "/api/parent/settings",
                headers=auth_b,
                json={"learner_id": learner_a, "difficulty_cap": 1},
            ).status_code
            == 404
        )
        assert (
            fam_b.post(
                "/api/parent/reset",
                headers=auth_b,
                json={"learner_id": learner_a, "scope": "all"},
            ).status_code
            == 404
        )
        assert (
            fam_b.patch(
                f"/api/parent/learners/{learner_a}", headers=auth_b, json={"name": "Hacked"}
            ).status_code
            == 404
        )
        assert fam_b.delete(f"/api/parent/learners/{learner_a}", headers=auth_b).status_code == 404

        # Cross-account token pairing: Family A's parent Bearer token MUST fail with Family B's cookie (401)
        assert fam_b.get("/api/parent/overview", headers=auth_a).status_code == 401


def test_db_backed_sessions_survive_app_restart(multi_env):
    _, eng = multi_env
    # Boot instance #1, log in, grab cookie & parent token
    app1 = _make_app_for_engine(eng)
    with TestClient(app1) as tc1:
        assert tc1.post(
            "/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASS}
        ).status_code == 200
        cookie_val = tc1.cookies.get("brightspark_session")
        assert cookie_val
        parent_headers = _parent_bearer(tc1, ADMIN_PIN)

    # Boot brand-new instance #2 on the same database — tokens must still be valid!
    app2 = _make_app_for_engine(eng)
    with TestClient(app2) as tc2:
        tc2.cookies.set("brightspark_session", cookie_val)
        assert tc2.get("/api/auth/status").json()["authenticated"] is True
        assert tc2.get("/api/skills").status_code == 200
        assert tc2.get("/api/parent/overview", headers=parent_headers).status_code == 200


def test_lossless_migration_from_0004_to_0005(tmp_path, monkeypatch):
    db_url = f"sqlite:///{tmp_path / 'legacy_0004.db'}"
    monkeypatch.setattr(settings, "parent_pin", ADMIN_PIN)
    monkeypatch.setattr(settings, "admin_email", ADMIN_EMAIL)
    monkeypatch.setattr(settings, "app_password", ADMIN_PASS)

    # Step 1: Migrate a fresh DB to revision 0004 (pre-multi-user schema)
    alembic_command.upgrade(_alembic_config(db_url), "0004")
    eng = create_db_engine(db_url)
    with eng.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO learner_settings "
                "(id, active_year_band, exam_board_focus, difficulty_cap, daily_target, updated_at) "
                "VALUES (1, 'Y4', 'ISEB', 2, 25, '2026-12-20 10:00:00')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO skills "
                "(id, subject, category, title, year_band, exam_boards, generator_key, "
                "generator_params_json, interaction, rule_summary) "
                "VALUES ('maths.times_tables_inverse', 'maths', 'arith', 'Times Tables', 'Y4', "
                "'[\"GL\"]', 'maths.times_tables_inverse', '{}', 'numeric', 'rule')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO skill_mastery "
                "(skill_id, mastery_score, streak, attempts_count, next_review_at, updated_at) "
                "VALUES ('maths.times_tables_inverse', 0.77, 4, 9, '2026-12-25 10:00:00', '2026-12-20 10:00:00')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO sessions "
                "(id, mode, year_band, exam_board, subject_filter, skill_filter, preset, "
                "target_count, timer_seconds, started_at, ended_at) "
                "VALUES ('legacy-sess-1', 'learn', 'Y4', 'ISEB', 'maths', NULL, 'standard', "
                "10, NULL, '2026-12-20 10:00:00', '2026-12-20 10:10:00')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO pending_questions "
                "(question_id, session_id, skill_id, question_json, created_at, graded_at, hints_given) "
                "VALUES ('legacy-q-1', 'legacy-sess-1', 'maths.times_tables_inverse', '{}', "
                "'2026-12-20 10:00:30', '2026-12-20 10:01:00', 0)"
            )
        )
        conn.execute(
            text(
                "INSERT INTO attempts "
                "(id, session_id, question_id, skill_id, seed, difficulty, year_band, "
                "question_snapshot_json, learner_response, is_correct, is_retry, distractor_tag, "
                "hints_used, time_ms, created_at) "
                "VALUES ('legacy-att-1', 'legacy-sess-1', 'legacy-q-1', 'maths.times_tables_inverse', "
                "42, 2, 'Y4', '{}', '56', 1, 0, NULL, 0, 2100, '2026-12-20 10:01:00')"
            )
        )

    # Step 2: Upgrade to head (0005) and run seed_database
    run_migrations(db_url)
    with Session(eng) as s:
        seed_database(s)
        acc = s.get(Account, DEFAULT_ACCOUNT_ID)
        assert acc is not None and acc.is_admin is True
        learner = s.get(Learner, DEFAULT_LEARNER_ID)
        assert learner is not None
        assert learner.exam_board_focus == "ISEB"
        assert learner.difficulty_cap == 2
        assert learner.daily_target == 25

        sm = s.get(SkillMastery, (DEFAULT_LEARNER_ID, "maths.times_tables_inverse"))
        assert sm is not None
        assert sm.mastery_score == 0.77
        assert sm.streak == 4
        assert sm.attempts_count == 9

        ps = s.get(PracticeSession, "legacy-sess-1")
        assert ps is not None and ps.learner_id == DEFAULT_LEARNER_ID

        att = s.get(Attempt, "legacy-att-1")
        assert att is not None and att.learner_id == DEFAULT_LEARNER_ID
