import json
import logging
import uuid
from pathlib import Path

import yaml
from sqlalchemy import inspect
from sqlmodel import Session, delete, select

from app.config import settings
from app.db.models import Account, Learner, Skill, SkillMastery, UserSession, utc_now
from app.security import hash_secret, verify_secret

CONTENT_DIR = Path(__file__).resolve().parents[2] / "content"
DEFAULT_ACCOUNT_ID = "00000000-0000-0000-0000-000000000001"
DEFAULT_LEARNER_ID = "00000000-0000-0000-0000-000000000002"

logger = logging.getLogger(__name__)


def multi_family_startup_problem(session: Session) -> str | None:
    """Block startup when invited families exist but the admin credentials are not safe to share."""
    if not inspect(session.get_bind()).has_table("accounts"):
        return None
    family = session.exec(select(Account.id).where(Account.is_admin == False)).first()
    if family is None:
        return None
    return settings.multi_family_problem()


def ensure_learner_mastery(session: Session, learner_id: str) -> None:
    """Create initial SkillMastery rows for every seeded skill this learner does not yet have."""
    now = utc_now()
    skill_ids = list(session.exec(select(Skill.id)).all())
    existing = set(
        session.exec(
            select(SkillMastery.skill_id).where(SkillMastery.learner_id == learner_id)
        ).all()
    )
    for skill_id in skill_ids:
        if skill_id not in existing:
            session.add(
                SkillMastery(
                    learner_id=learner_id,
                    skill_id=skill_id,
                    mastery_score=0.30,
                    streak=0,
                    attempts_count=0,
                    next_review_at=now,
                    updated_at=now,
                )
            )


def seed_database(session: Session) -> int:
    """Idempotently seed skills, bootstrap the default admin account & learner, and ensure mastery."""
    skills_path = CONTENT_DIR / "skills.yaml"
    with skills_path.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    skills_list = raw.get("skills", [])
    now = utc_now()
    for item in skills_list:
        skill_id = item["id"]
        existing = session.get(Skill, skill_id)
        params_json = json.dumps(item.get("generator_params", {}))
        boards_json = json.dumps(item.get("exam_boards", ["GL", "ISEB"]))
        if existing is None:
            session.add(
                Skill(
                    id=skill_id,
                    subject=item["subject"],
                    category=item["category"],
                    title=item["title"],
                    year_band=item.get("year_band", "Y4"),
                    exam_boards=boards_json,
                    generator_key=item["generator_key"],
                    generator_params_json=params_json,
                    interaction=item.get("interaction", "mcq"),
                    rule_summary=item["rule_summary"],
                )
            )
        else:
            existing.subject = item["subject"]
            existing.category = item["category"]
            existing.title = item["title"]
            existing.year_band = item.get("year_band", "Y4")
            existing.exam_boards = boards_json
            existing.generator_key = item["generator_key"]
            existing.generator_params_json = params_json
            existing.interaction = item.get("interaction", "mcq")
            existing.rule_summary = item["rule_summary"]

    session.flush()

    # Bootstrap or hydrate the initial admin account from .env credentials.
    accounts = list(session.exec(select(Account)).all())
    if not accounts:
        admin_acc = Account(
            id=DEFAULT_ACCOUNT_ID,
            email=settings.effective_admin_email,
            display_name="Family Account",
            password_hash=hash_secret(settings.effective_app_password),
            parent_pin_hash=hash_secret(settings.parent_pin.strip()),
            is_admin=True,
            created_at=now,
        )
        session.add(admin_acc)
        session.flush()
        accounts = [admin_acc]
    else:
        for acc in accounts:
            if acc.id == DEFAULT_ACCOUNT_ID:
                # Keep the bootstrap admin account synced with .env credentials on startup,
                # and sign out existing sessions when a credential changes.
                if not acc.password_hash or not verify_secret(
                    settings.effective_app_password, acc.password_hash
                ):
                    acc.password_hash = hash_secret(settings.effective_app_password)
                    session.exec(delete(UserSession).where(UserSession.account_id == acc.id))
                if not acc.parent_pin_hash or not verify_secret(
                    settings.parent_pin.strip(), acc.parent_pin_hash
                ):
                    acc.parent_pin_hash = hash_secret(settings.parent_pin.strip())
                    session.exec(
                        delete(UserSession).where(
                            UserSession.account_id == acc.id, UserSession.kind == "parent"
                        )
                    )
                if acc.email != settings.effective_admin_email:
                    conflict = session.exec(
                        select(Account).where(
                            Account.email == settings.effective_admin_email,
                            Account.id != acc.id,
                        )
                    ).first()
                    if conflict is None:
                        acc.email = settings.effective_admin_email
                    else:
                        logger.warning(
                            "ADMIN_EMAIL %s already belongs to another family; the admin still "
                            "signs in as %s. Choose a different ADMIN_EMAIL.",
                            settings.effective_admin_email,
                            acc.email,
                        )

    # Ensure every account has at least one learner profile and full mastery rows.
    for acc in accounts:
        learners = list(session.exec(select(Learner).where(Learner.account_id == acc.id)).all())
        if not learners:
            lid = DEFAULT_LEARNER_ID if acc.id == DEFAULT_ACCOUNT_ID else str(uuid.uuid4())
            default_learner = Learner(
                id=lid,
                account_id=acc.id,
                name="Learner 1",
                avatar_color="sky",
                created_at=now,
                updated_at=now,
            )
            session.add(default_learner)
            session.flush()
            learners = [default_learner]
        for learner in learners:
            ensure_learner_mastery(session, learner.id)

    session.commit()
    return len(skills_list)
