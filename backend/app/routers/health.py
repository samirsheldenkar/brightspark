import json
import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, text
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select

from app.config import settings
from app.db.database import get_session
from app.db.models import Learner, Skill, SkillMastery
from app.deps import AuthContext, require_auth_context
from app.schemas.api import HealthResponse, LearnerSettingsDTO, SkillWithMastery
from app.services.selector import eligible_year_bands

router = APIRouter(prefix="/api", tags=["health"])
logger = logging.getLogger(__name__)


def list_learner_skills(
    db: Session,
    learner_id: str,
    year_band: str | None = None,
    subject: str | None = None,
) -> list[SkillWithMastery]:
    stmt = (
        select(Skill, SkillMastery)
        .join(SkillMastery, Skill.id == SkillMastery.skill_id)
        .where(SkillMastery.learner_id == learner_id)
    )
    rows = list(db.exec(stmt).all())
    allowed = eligible_year_bands(year_band) if year_band else None

    result: list[SkillWithMastery] = []
    for skill, mastery in rows:
        if allowed and skill.year_band not in allowed:
            continue
        if subject and subject != "all" and skill.subject != subject:
            continue
        result.append(
            SkillWithMastery(
                id=skill.id,
                subject=skill.subject,
                category=skill.category,
                title=skill.title,
                year_band=skill.year_band,
                exam_boards=json.loads(skill.exam_boards or '["GL", "ISEB"]'),
                interaction=skill.interaction,
                rule_summary=skill.rule_summary,
                mastery_score=mastery.mastery_score,
                streak=mastery.streak,
                attempts_count=mastery.attempts_count,
                next_review_at=mastery.next_review_at,
            )
        )
    result.sort(key=lambda s: (s.subject, s.year_band, s.id))
    return result


def learner_settings_dto(db: Session, learner: Learner) -> LearnerSettingsDTO:
    seeded_bands = sorted(set(db.exec(select(Skill.year_band).distinct()).all())) or ["Y4"]
    return LearnerSettingsDTO(
        active_year_band=learner.active_year_band,
        exam_board_focus=learner.exam_board_focus,
        difficulty_cap=learner.difficulty_cap,
        daily_target=learner.daily_target,
        available_year_bands=seeded_bands,
    )


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_session)) -> HealthResponse:
    try:
        db.exec(text("SELECT 1"))
        skills_count = db.exec(select(func.count()).select_from(Skill)).one()
        db_ok = True
    except SQLAlchemyError:
        logger.exception("Health check database probe failed")
        skills_count, db_ok = 0, False
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        db_ok=db_ok,
        llm_configured=settings.llm_configured,
        skills_count=skills_count,
    )


@router.get("/skills", response_model=list[SkillWithMastery])
def list_skills(
    year_band: str | None = Query(default=None),
    subject: str | None = Query(default=None),
    ctx: AuthContext = Depends(require_auth_context),
    db: Session = Depends(get_session),
) -> list[SkillWithMastery]:
    return list_learner_skills(db, ctx.learner.id, year_band=year_band, subject=subject)


@router.get("/settings", response_model=LearnerSettingsDTO)
def get_settings(
    ctx: AuthContext = Depends(require_auth_context),
    db: Session = Depends(get_session),
) -> LearnerSettingsDTO:
    return learner_settings_dto(db, ctx.learner)
