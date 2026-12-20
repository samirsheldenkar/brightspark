import json
from pathlib import Path

import yaml
from sqlmodel import Session

from app.db.models import LearnerSettings, Skill, SkillMastery, utc_now

CONTENT_DIR = Path(__file__).resolve().parents[2] / "content"


def seed_database(session: Session) -> int:
    """Idempotently seed default LearnerSettings, 24 Phase 1 Year 4 skills, and initial mastery."""
    settings_row = session.get(LearnerSettings, 1)
    if settings_row is None:
        session.add(LearnerSettings(id=1, updated_at=utc_now()))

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

        mastery = session.get(SkillMastery, skill_id)
        if mastery is None:
            session.add(
                SkillMastery(
                    skill_id=skill_id,
                    mastery_score=0.30,
                    streak=0,
                    attempts_count=0,
                    next_review_at=now,
                    updated_at=now,
                )
            )

    session.commit()
    return len(skills_list)

