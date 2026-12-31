import random
from datetime import UTC, datetime, timedelta

from sqlmodel import Session, SQLModel, create_engine

from app.db.models import Skill, SkillMastery
from app.db.seed import DEFAULT_LEARNER_ID, seed_database
from app.services.mastery import update_skill_mastery
from app.services.selector import map_mastery_to_difficulty, select_next_skill


def _make_memory_session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    SQLModel.metadata.create_all(engine)
    session = Session(engine)
    seed_database(session)
    return session


def test_ema_mastery_and_spaced_repetition_progression():
    now = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
    m = SkillMastery(
        learner_id=DEFAULT_LEARNER_ID,
        skill_id="maths.times_tables_inverse",
        mastery_score=0.30,
        streak=0,
        attempts_count=0,
        next_review_at=now,
        updated_at=now,
    )

    # 1st correct (0 hints): 0.75*0.30 + 0.25*1.0 = 0.475; streak=1 -> 1d
    update_skill_mastery(m, is_correct=True, hints_used=0, now=now)
    assert m.mastery_score == 0.475
    assert m.streak == 1
    assert m.next_review_at == now + timedelta(days=1)

    # 2nd correct (0 hints): streak=2 -> 3d
    update_skill_mastery(m, is_correct=True, hints_used=0, now=now)
    assert m.streak == 2
    assert m.next_review_at == now + timedelta(days=3)

    # 3rd correct (1 hint -> credit 0.75): streak=3 -> 7d
    before = m.mastery_score
    update_skill_mastery(m, is_correct=True, hints_used=1, now=now)
    assert m.streak == 3
    assert m.mastery_score == round(0.75 * before + 0.25 * 0.75, 4)
    assert m.next_review_at == now + timedelta(days=7)

    # 4th correct (0 hints): streak=4 -> 14d
    update_skill_mastery(m, is_correct=True, hints_used=0, now=now)
    assert m.streak == 4
    assert m.next_review_at == now + timedelta(days=14)

    # 5th correct with 2 hints -> credit 0.50, 1d review, streak preserved
    before2 = m.mastery_score
    update_skill_mastery(m, is_correct=True, hints_used=2, now=now)
    assert m.mastery_score == round(0.75 * before2 + 0.25 * 0.50, 4)
    assert m.streak == 4
    assert m.next_review_at == now + timedelta(days=1)

    # Miss: streak resets to 0, mastery drops, 1d review
    before3 = m.mastery_score
    update_skill_mastery(m, is_correct=False, hints_used=0, now=now)
    assert m.streak == 0
    assert m.mastery_score == round(0.75 * before3, 4)
    assert m.next_review_at == now + timedelta(days=1)


def test_difficulty_mapping_and_cap():
    assert map_mastery_to_difficulty(0.90, attempts_count=0, difficulty_cap=3) == 1
    assert map_mastery_to_difficulty(0.35, attempts_count=3, difficulty_cap=3) == 1
    assert map_mastery_to_difficulty(0.60, attempts_count=3, difficulty_cap=3) == 2
    assert map_mastery_to_difficulty(0.85, attempts_count=5, difficulty_cap=3) == 3
    assert map_mastery_to_difficulty(0.85, attempts_count=5, difficulty_cap=2) == 2


def test_selector_60_25_15_and_cumulative_year_band_filtering():
    with _make_memory_session() as db:
        now = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
        # Add mock Y5 and Y6 skills to verify forward-compatible cumulative band filtering
        for band in ("Y5", "Y6"):
            sid = f"maths.future_{band.lower()}"
            db.add(
                Skill(
                    id=sid,
                    subject="maths",
                    category="future",
                    title=f"Future {band}",
                    year_band=band,
                    generator_key="maths.times_tables_inverse",
                    rule_summary="Future rule.",
                )
            )
            db.add(
                SkillMastery(
                    learner_id=DEFAULT_LEARNER_ID,
                    skill_id=sid,
                    mastery_score=0.30,
                    streak=0,
                    attempts_count=0,
                    next_review_at=now,
                    updated_at=now,
                )
            )
        db.commit()

        # Y4 selection must NEVER return Y5 or Y6 skills
        rng = random.Random(7)
        for _ in range(80):
            sk, diff = select_next_skill(
                db, learner_id=DEFAULT_LEARNER_ID, year_band="Y4", subject_filter="maths", rng=rng, now=now
            )
            assert sk.year_band == "Y4"
            assert 1 <= diff <= 3

        # Y5 selection may draw Y4 or Y5, never Y6
        y5_seen = set()
        for _ in range(80):
            sk, _ = select_next_skill(
                db, learner_id=DEFAULT_LEARNER_ID, year_band="Y5", subject_filter="maths", rng=rng, now=now
            )
            assert sk.year_band in ("Y4", "Y5")
            y5_seen.add(sk.year_band)
        assert "Y5" in y5_seen

        # Y6 selection can draw Y6
        y6_seen = set()
        for _ in range(100):
            sk, _ = select_next_skill(
                db, learner_id=DEFAULT_LEARNER_ID, year_band="Y6", subject_filter="maths", rng=rng, now=now
            )
            y6_seen.add(sk.year_band)
        assert "Y6" in y6_seen

