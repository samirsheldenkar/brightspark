import random
from datetime import UTC, datetime

from sqlmodel import Session, select

from app.db.models import Skill, SkillMastery

YEAR_BAND_ORDER = {"Y4": 1, "Y5": 2, "Y6": 3}


def eligible_year_bands(year_band: str) -> set[str]:
    rank = YEAR_BAND_ORDER.get(year_band, 1)
    return {band for band, r in YEAR_BAND_ORDER.items() if r <= rank}


def map_mastery_to_difficulty(
    mastery_score: float, attempts_count: int, difficulty_cap: int = 3
) -> int:
    if attempts_count == 0 or mastery_score < 0.45:
        raw = 1
    elif mastery_score <= 0.75:
        raw = 2
    else:
        raw = 3
    return max(1, min(raw, max(1, min(3, difficulty_cap))))


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def select_next_skill(
    session: Session,
    learner_id: str,
    year_band: str = "Y4",
    subject_filter: str = "all",
    difficulty_cap: int = 3,
    exclude_skill_id: str | None = None,
    skill_filter: str | None = None,
    rng: random.Random | None = None,
    now: datetime | None = None,
) -> tuple[Skill, int]:
    """Adaptive 60/25/15 skill sampler filtered by learner, cumulative year band, and subject.

    Buckets:
      - 60% Due / Weak: attempts > 0 and (next_review_at <= now or mastery < 0.55)
      - 25% Active / Unseen: attempts == 0 or 0.55 <= mastery < 0.80
      - 15% Retention / Stretch: mastery >= 0.80
    """
    r = rng or random.Random()
    ts = now or datetime.now(UTC)
    allowed_bands = eligible_year_bands(year_band)

    stmt = (
        select(Skill, SkillMastery)
        .join(SkillMastery, Skill.id == SkillMastery.skill_id)
        .where(SkillMastery.learner_id == learner_id)
    )
    rows = list(session.exec(stmt).all())

    eligible = [
        (skill, mastery)
        for skill, mastery in rows
        if skill.year_band in allowed_bands
        and (subject_filter == "all" or skill.subject == subject_filter)
        and (skill_filter is None or skill.id == skill_filter)
    ]
    if not eligible:
        raise ValueError(f"No skills available for year_band={year_band}, subject={subject_filter}")

    if exclude_skill_id and len(eligible) > 1:
        filtered = [pair for pair in eligible if pair[0].id != exclude_skill_id]
        if filtered:
            eligible = filtered

    due_weak: list[tuple[Skill, SkillMastery]] = []
    active_unseen: list[tuple[Skill, SkillMastery]] = []
    retention: list[tuple[Skill, SkillMastery]] = []

    for skill, mastery in eligible:
        review_due = _ensure_utc(mastery.next_review_at) <= ts
        if mastery.attempts_count > 0 and (review_due or mastery.mastery_score < 0.55):
            due_weak.append((skill, mastery))
        elif mastery.attempts_count == 0 or mastery.mastery_score < 0.80:
            active_unseen.append((skill, mastery))
        else:
            retention.append((skill, mastery))

    due_weak.sort(key=lambda pair: (pair[1].mastery_score, _ensure_utc(pair[1].next_review_at)))

    buckets: list[tuple[float, list[tuple[Skill, SkillMastery]], str]] = [
        (0.60, due_weak, "due_weak"),
        (0.25, active_unseen, "active_unseen"),
        (0.15, retention, "retention"),
    ]
    non_empty = [(w, b, name) for w, b, name in buckets if b]
    total_w = sum(w for w, _, _ in non_empty)
    roll = r.random() * total_w
    acc = 0.0
    chosen_bucket = non_empty[0][1]
    chosen_name = non_empty[0][2]
    for w, b, name in non_empty:
        acc += w
        if roll <= acc:
            chosen_bucket = b
            chosen_name = name
            break

    if chosen_name == "due_weak":
        # Pick from top 3 weakest/most overdue so sessions stay varied while targeting gaps
        top_k = chosen_bucket[: min(3, len(chosen_bucket))]
        skill, mastery = r.choice(top_k)
    elif chosen_name == "active_unseen":
        # Weight current year_band 2x over earlier bands when Y5/Y6 active
        weights = [2.0 if s.year_band == year_band else 1.0 for s, _ in chosen_bucket]
        skill, mastery = r.choices(chosen_bucket, weights=weights, k=1)[0]
    else:
        skill, mastery = r.choice(chosen_bucket)

    difficulty = map_mastery_to_difficulty(
        mastery_score=mastery.mastery_score,
        attempts_count=mastery.attempts_count,
        difficulty_cap=difficulty_cap,
    )
    return skill, difficulty

