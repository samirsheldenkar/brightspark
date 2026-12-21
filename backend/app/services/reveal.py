from app.db.models import Attempt, PracticeSession

MAX_LEARN_ATTEMPTS = 3


def answer_revealed(ps: PracticeSession, attempts: list[Attempt]) -> bool:
    """Whether the learner may now see the correct answer and explanation for one question.

    `attempts` are all graded attempts for that question within `ps`.
    """
    if ps.ended_at is not None:
        return True
    if not attempts or ps.mode == "mock":
        return False
    if ps.mode != "learn":
        return True
    if any(a.is_correct for a in attempts):
        return True
    return len(attempts) >= MAX_LEARN_ATTEMPTS
