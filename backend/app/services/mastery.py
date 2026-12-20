from datetime import UTC, datetime, timedelta

from app.db.models import SkillMastery

EMA_ALPHA = 0.25


def compute_performance_credit(is_correct: bool, hints_used: int) -> float:
    if not is_correct:
        return 0.0
    if hints_used <= 0:
        return 1.0
    if hints_used == 1:
        return 0.75
    return 0.50


def spaced_repetition_days(streak: int) -> int:
    if streak <= 1:
        return 1
    if streak == 2:
        return 3
    if streak == 3:
        return 7
    return 14


def update_skill_mastery(
    mastery: SkillMastery,
    is_correct: bool,
    hints_used: int = 0,
    now: datetime | None = None,
) -> SkillMastery:
    """Update SkillMastery in-place using EMA (alpha=0.25) with hint-credit scaling & spaced repetition."""
    ts = now or datetime.now(UTC)
    credit = compute_performance_credit(is_correct=is_correct, hints_used=hints_used)

    new_score = (1.0 - EMA_ALPHA) * mastery.mastery_score + EMA_ALPHA * credit
    mastery.mastery_score = round(max(0.0, min(1.0, new_score)), 4)
    mastery.attempts_count += 1

    if is_correct and hints_used <= 1:
        mastery.streak += 1
        days = spaced_repetition_days(mastery.streak)
    elif is_correct and hints_used >= 2:
        mastery.streak = max(1, mastery.streak)
        days = 1
    else:
        mastery.streak = 0
        days = 1

    mastery.next_review_at = ts + timedelta(days=days)
    mastery.updated_at = ts
    return mastery

