from app.generators import get_generator
from app.schemas.question import Question, TextBlock
from app.services.grading import grade_response


def test_mcq_grading_and_distractor_capture():
    q = get_generator("vr.letter_codes")(1, 10, None)
    is_ok, tag = grade_response(q, q.answer.lower())
    assert is_ok is True
    assert tag is None

    wrong_opt = next(o for o in q.options if o.id != q.answer)
    is_ok, tag = grade_response(q, wrong_opt.id)
    assert is_ok is False
    assert tag == wrong_opt.distractor_tag


def test_numeric_grading_units_decimals_and_money():
    q_money = Question(
        id="q-money",
        skill_id="maths.money_word_problems",
        subject="maths",
        year_band="Y4",
        difficulty=1,
        seed=1,
        interaction="numeric",
        prompt=[TextBlock(content="Change?")],
        answer="1.50",
        accepted_answers=["£1.50", "150p"],
        unit_label="£",
        hints=["h1", "h2"],
        explanation="exp",
        rule_summary="rule",
    )
    assert grade_response(q_money, "1.50") == (True, None)
    assert grade_response(q_money, "1.5") == (True, None)
    assert grade_response(q_money, "£1.50") == (True, None)
    assert grade_response(q_money, "150p") == (True, None)
    assert grade_response(q_money, "2.50") == (False, "numeric_calculation_error")

    q_area = Question(
        id="q-area",
        skill_id="maths.perimeter_area",
        subject="maths",
        year_band="Y4",
        difficulty=1,
        seed=1,
        interaction="numeric",
        prompt=[TextBlock(content="Area?")],
        answer="24",
        unit_label="cm²",
        hints=["h1", "h2"],
        explanation="exp",
        rule_summary="rule",
    )
    assert grade_response(q_area, "24 cm²") == (True, None)
    assert grade_response(q_area, "24cm2") == (True, None)
    assert grade_response(q_area, "24.0") == (True, None)
    assert grade_response(q_area, "abc") == (False, "numeric_calculation_error")

    q_time = Question(
        id="q-mins",
        skill_id="maths.measures_conversion",
        subject="maths",
        year_band="Y4",
        difficulty=2,
        seed=1,
        interaction="numeric",
        prompt=[TextBlock(content="Minutes?")],
        answer="140",
        unit_label="minutes",
        hints=["h1", "h2"],
        explanation="exp",
        rule_summary="rule",
    )
    assert grade_response(q_time, "140 minutes") == (True, None)
    assert grade_response(q_time, "140 mins") == (True, None)

    q_temp = Question(
        id="q-temp",
        skill_id="maths.data_handling",
        subject="maths",
        year_band="Y4",
        difficulty=3,
        seed=1,
        interaction="numeric",
        prompt=[TextBlock(content="Rise?")],
        answer="6",
        unit_label="°C",
        hints=["h1", "h2"],
        explanation="exp",
        rule_summary="rule",
    )
    assert grade_response(q_temp, "6°C") == (True, None)
    assert grade_response(q_temp, "6 °c") == (True, None)


def test_short_input_normalization():
    q = Question(
        id="q-short",
        skill_id="vr.hidden_words",
        subject="vr",
        year_band="Y4",
        difficulty=1,
        seed=1,
        interaction="short_input",
        prompt=[TextBlock(content="Hidden word?")],
        answer="gate",
        hints=["h1", "h2"],
        explanation="exp",
        rule_summary="rule",
    )
    assert grade_response(q, "  GATE. ") == (True, None)
    assert grade_response(q, "goat") == (False, "short_input_mismatch")

