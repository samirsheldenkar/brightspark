import re
from decimal import Decimal, InvalidOperation
from fractions import Fraction

from app.schemas.question import Question


def _normalize_short_text(value: str) -> str:
    cleaned = re.sub(r"\s+", " ", value.strip()).lower()
    cleaned = cleaned.rstrip(".!?,;:")
    return cleaned


def _parse_numeric_value(raw: str, is_money: bool = False) -> Decimal | None:
    value = _parse_numeric_value_unchecked(raw, is_money)
    # Decimal accepts "NaN"/"sNaN"/"Infinity"; NaN comparisons raise InvalidOperation.
    if value is None or not value.is_finite():
        return None
    return value


def _parse_numeric_value_unchecked(raw: str, is_money: bool) -> Decimal | None:
    s = raw.strip().lower().replace(",", "")
    if not s:
        return None

    # Handle explicit pence suffix on money questions (e.g. "150p" -> £1.50)
    has_pence = s.endswith("p") and not s.startswith("£")
    if has_pence:
        s_num = s[:-1].strip()
        try:
            val = Decimal(s_num)
            return val / Decimal(100) if is_money else val
        except InvalidOperation:
            return None

    # Strip known prefixes/suffixes (longest first)
    s = s.removeprefix("£").strip()
    for suffix in (
        "minutes", "minute", "seconds", "second", "mins", "secs", "days", "day",
        "min", "sec", "cm²", "cm2", "m²", "m2", "°c", "km", "cm", "mm", "kg", "ml",
        "m", "g", "l", "%", "°",
    ):
        if s.endswith(suffix):
            s = s[: -len(suffix)].strip()
            break

    if "/" in s:
        try:
            frac = Fraction(s)
            return Decimal(frac.numerator) / Decimal(frac.denominator)
        except (ValueError, ZeroDivisionError):
            return None

    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def grade_response(question: Question, learner_response: str) -> tuple[bool, str | None]:
    """Deterministically grade learner_response against Question.

    Returns (is_correct, distractor_tag).
    """
    if question.interaction == "mcq":
        resp = learner_response.strip().upper()
        if resp == question.answer.strip().upper():
            return True, None
        for opt in question.options:
            if opt.id.upper() == resp:
                return False, opt.distractor_tag
        return False, None

    if question.interaction == "short_input":
        resp = _normalize_short_text(learner_response)
        valid = {_normalize_short_text(question.answer)} | {
            _normalize_short_text(a) for a in question.accepted_answers
        }
        if resp in valid:
            return True, None
        return False, "short_input_mismatch"

    # numeric
    is_money = question.unit_label == "£" or question.skill_id == "maths.money_word_problems"
    resp_val = _parse_numeric_value(learner_response, is_money=is_money)
    if resp_val is None:
        return False, "numeric_calculation_error"

    targets = [question.answer, *question.accepted_answers]
    for t in targets:
        t_val = _parse_numeric_value(t, is_money=is_money)
        if t_val is not None and abs(resp_val - t_val) < Decimal("1e-9"):
            return True, None

    return False, "numeric_calculation_error"

