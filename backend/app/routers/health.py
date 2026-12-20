import json

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session, select

from app.config import settings
from app.db.database import get_session
from app.db.models import LearnerSettings, Skill, SkillMastery
from app.schemas.api import HealthResponse, LearnerSettingsDTO, SkillWithMastery
from app.services.selector import eligible_year_bands

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_session)) -> HealthResponse:
    skills = list(db.exec(select(Skill)).all())
    return HealthResponse(
        status="ok",
        db_ok=True,
        llm_configured=settings.llm_configured,
        skills_count=len(skills),
    )


@router.get("/skills", response_model=list[SkillWithMastery])
def list_skills(
    year_band: str | None = Query(default=None),
    subject: str | None = Query(default=None),
    db: Session = Depends(get_session),
) -> list[SkillWithMastery]:
    stmt = select(Skill, SkillMastery).join(SkillMastery, Skill.id == SkillMastery.skill_id)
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


@router.get("/settings", response_model=LearnerSettingsDTO)
def get_settings(db: Session = Depends(get_session)) -> LearnerSettingsDTO:
    row = db.get(LearnerSettings, 1)
    seeded_bands = sorted({s.year_band for s in db.exec(select(Skill)).all()}) or ["Y4"]
    if row is None:
        return LearnerSettingsDTO(
            active_year_band="Y4",
            exam_board_focus="GL",
            difficulty_cap=3,
            daily_target=15,
            available_year_bands=seeded_bands,
        )
    return LearnerSettingsDTO(
        active_year_band=row.active_year_band,
        exam_board_focus=row.exam_board_focus,
        difficulty_cap=row.difficulty_cap,
        daily_target=row.daily_target,
        available_year_bands=seeded_bands,
    )

