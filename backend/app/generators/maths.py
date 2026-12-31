import math
import random
from typing import Any

from app.generators.base import (
    build_fixed_mcq,
    build_text_mcq,
    deterministic_id,
    register_generator,
    validate_question,
)
from app.schemas.question import Question, SvgBlock, TextBlock

_NAMES = [
    "Amira", "Oliver", "Maya", "Noah", "Priya", "Ethan", "Zara", "Leo", "Freya", "Tariq",
    "Isla", "Arthur", "Clara", "Sam", "Hannah", "Ben",
]


def _int_to_roman(num: int) -> str:
    pairs = [
        (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
        (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
        (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
    ]
    out: list[str] = []
    n = num
    for val, sym in pairs:
        while n >= val:
            out.append(sym)
            n -= val
    return "".join(out)


def _gen_mtc_item(
    rng: random.Random, skill_id: str, difficulty: int, seed: int, rule: str
) -> Question:
    # The statutory Year 4 Multiplication Tables Check asks multiplication facts only,
    # from the 2 to 12 times tables, whatever the learner's mastery level.
    a = rng.randint(2, 12)
    b = rng.randint(2, 12)
    product = a * b
    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="maths",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="numeric",
        prompt=[TextBlock(content=f"{a} × {b} =")],
        answer=str(product),
        hints=[
            f"Count up in {a}s, {b} times.",
            rule,
            f"Start from {a} × {b - 1} = {a * (b - 1)}, then add {a}.",
        ],
        explanation=f"{a} × {b} = {product}.",
        rule_summary=rule,
        metadata={"mtc": True, "time_limit_seconds": 6},
    )
    validate_question(q)
    return q


def _gen_relational_comparison(
    rng: random.Random, skill_id: str, difficulty: int, seed: int, rule: str
) -> Question:
    """Compare two arithmetic expressions with <, =, or > without full calculation."""
    n = rng.randint(3, 12)
    kind = rng.choice(["repeated_add_near_mult", "zero_mult", "one_mult", "distributive"])
    if kind == "repeated_add_near_mult":
        k = rng.randint(3, 6)
        delta = rng.choice([-1, 0, 1])  # left has k copies; right has (k + 1)*n - n + delta*n
        lhs_expr = " + ".join([str(n)] * k)
        if delta == 0:
            rhs_expr = f"{n} × {k + 1} − {n}"
            lhs_val, rhs_val = k * n, k * n
            why = f"both sides equal {k} lots of {n} ({k} × {n} = {lhs_val})"
        elif delta == 1:
            rhs_expr = f"{n} × {k} + {n}"
            lhs_val, rhs_val = k * n, (k + 1) * n
            why = f"the left side is {k} lots of {n}, while the right side is {k + 1} lots of {n}"
        else:
            rhs_expr = f"{n} × {k + 1} − {2 * n}"
            lhs_val, rhs_val = k * n, (k - 1) * n
            why = f"the left side is {k} lots of {n}, while the right side is {k - 1} lots of {n}"
        tag_wrong = "relational_comparison_error"
    elif kind == "zero_mult":
        k = rng.randint(2, 4)
        rhs_k = rng.choice([k - 1, k, k + 1])
        lhs_expr = " + ".join([str(n)] * k) + f" + ({n} × 0)"
        rhs_expr = f"{rhs_k} × {n}"
        lhs_val, rhs_val = k * n, rhs_k * n
        why = f"{n} × 0 = 0, so the left side is just {k} lots of {n} ({lhs_val}), compared with {rhs_k} lots of {n} ({rhs_val})"
        tag_wrong = "multiply_by_zero_error"
    elif kind == "one_mult":
        k = rng.randint(2, 5)
        rhs_k = rng.choice([k - 1, k, k + 1])
        lhs_expr = f"{k} × {n} × 1"
        rhs_expr = f"{rhs_k} × {n} + ({n} × 0)"
        lhs_val, rhs_val = k * n, rhs_k * n
        why = f"multiplying by 1 keeps the value unchanged and {n} × 0 = 0, so we compare {k} × {n} with {rhs_k} × {n}"
        tag_wrong = "multiply_by_zero_error"
    else:
        a = rng.randint(2, 6)
        b = rng.randint(2, 5)
        shift = rng.choice([-1, 0, 1])
        lhs_expr = f"({a} × {n}) + ({b} × {n})"
        rhs_expr = f"{a + b + shift} × {n}"
        lhs_val, rhs_val = (a + b) * n, (a + b + shift) * n
        why = f"{a} lots of {n} plus {b} lots of {n} makes {a + b} lots of {n}, compared with {a + b + shift} lots of {n}"
        tag_wrong = "relational_comparison_error"

    if rng.random() < 0.5:
        lhs_expr, rhs_expr = rhs_expr, lhs_expr
        lhs_val, rhs_val = rhs_val, lhs_val

    sym = "<" if lhs_val < rhs_val else (">" if lhs_val > rhs_val else "=")
    entries = [(s, None if s == sym else tag_wrong) for s in ("<", "=", ">")]
    options, ans_id = build_fixed_mcq(entries)
    stem = (
        "Complete the statement below using <, = or >. You do not need to calculate each side:\n\n"
        f"{lhs_expr}   □   {rhs_expr}"
    )
    hints = [
        f"Count how many lots of {n} are on each side instead of multiplying everything out.",
        "Remember: any number multiplied by 0 equals 0, and any number multiplied by 1 stays the same.",
        f"Compare the number of {n}s on the left ({lhs_val // n}) with the right ({rhs_val // n}).",
    ]
    explanation = f"The correct symbol is '{sym}' because {why}."
    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="maths",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=stem)],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
    )
    validate_question(q)
    return q


@register_generator("maths.times_tables_inverse")
def gen_times_tables_inverse(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.times_tables_inverse"
    rule = "Multiplication and division are opposites—if you know a × b = c, then c ÷ b = a."

    if params and params.get("mtc"):
        return _gen_mtc_item(rng, skill_id, difficulty, seed, rule)

    if difficulty == 1:
        a = rng.choice([2, 3, 4, 5, 10])
        b = rng.randint(2, 10)
        product = a * b
        if rng.random() < 0.5:
            stem = f"Work out: {a} × {b} ="
            ans = product
            hints = [
                f"Count up in {a}s, {b} times.",
                rule,
                f"Start with {a} × {max(1, b - 1)} = {a * (b - 1)}, then add {a}.",
            ]
            explanation = f"{a} × {b} = {product}."
        else:
            stem = f"Work out: {product} ÷ {a} ="
            ans = b
            hints = [
                f"Ask yourself: what number multiplied by {a} makes {product}?",
                rule,
                f"Count in {a}s until you reach {product}: {a}, {2 * a}, ...",
            ]
            explanation = f"Since {a} × {b} = {product}, {product} ÷ {a} = {b}."
    elif difficulty == 2:
        variant = rng.choice(["div", "missing_factor", "mul", "relational"])
        if variant == "relational":
            return _gen_relational_comparison(rng, skill_id, difficulty, seed, rule)
        a = rng.randint(6, 12)
        b = rng.randint(3, 12)
        product = a * b
        if variant == "div":
            stem = f"Calculate: {product} ÷ {a} ="
            ans = b
            hints = [
                f"Think of your {a} times table to reach {product}.",
                rule,
                f"{a} × 5 = {a * 5}; see how many more {a}s you need to reach {product}.",
            ]
            explanation = f"{a} × {b} = {product}, so {product} ÷ {a} = {b}."
        elif variant == "missing_factor":
            stem = f"Find the missing number:  ? × {a} = {product}"
            ans = b
            hints = [
                f"Use the inverse operation: divide {product} by {a}.",
                rule,
                f"Work out {product} ÷ {a} using your {a} times table.",
            ]
            explanation = f"Dividing {product} by {a} gives {b}, because {b} × {a} = {product}."
        else:
            stem = f"Calculate: {a} × {b} ="
            ans = product
            hints = [
                f"Break {b} into easier parts if needed (for example {b - 1} + 1).",
                rule,
                f"{a} × {min(b, 5)} = {a * min(b, 5)}; build up from there.",
            ]
            explanation = f"{a} × {b} = {product}."
    else:
        variant = rng.choice(["two_digit_mul", "missing_div", "three_numbers", "div_2digit", "relational"])
        if variant == "relational":
            return _gen_relational_comparison(rng, skill_id, difficulty, seed, rule)
        if variant == "two_digit_mul":
            tens = rng.randint(1, 3) * 10
            ones = rng.randint(2, 9)
            n = tens + ones
            m = rng.randint(3, 8)
            ans = n * m
            stem = f"Work out mentally by partitioning: {n} × {m} ="
            hints = [
                f"Split {n} into {tens} and {ones}.",
                "Multiply each part separately, then add the two answers together.",
                f"First work out {tens} × {m} = {tens * m}, then add {ones} × {m}.",
            ]
            explanation = f"{tens} × {m} = {tens * m} and {ones} × {m} = {ones * m}; {tens * m} + {ones * m} = {ans}."
        elif variant == "three_numbers":
            # DfE Y4: multiply together three numbers using convenient associative pairs
            p1, p2 = rng.choice([(2, 5), (4, 5), (5, 6), (5, 8), (2, 15)])
            third = rng.randint(3, 9)
            factors = [p1, third, p2]
            rng.shuffle(factors)
            ans = p1 * p2 * third
            stem = f"Multiply these three numbers together:  {factors[0]} × {factors[1]} × {factors[2]} ="
            hints = [
                "Multiplication can be done in any order—pair two numbers that make a tidy multiple of 10 first.",
                f"Notice that {p1} × {p2} = {p1 * p2}.",
                f"Now multiply {p1 * p2} × {third}.",
            ]
            explanation = f"Reordering gives ({p1} × {p2}) × {third} = {p1 * p2} × {third} = {ans}."
        elif variant == "div_2digit":
            divisor = rng.choice([3, 4, 5, 6, 7, 8])
            quotient = rng.randint(13, 24)
            dividend = divisor * quotient
            ans = quotient
            stem = f"Divide using partitioning or short division:  {dividend} ÷ {divisor} ="
            ten_part = divisor * 10
            rem = dividend - ten_part
            hints = [
                f"Partition {dividend} into an easy multiple of {divisor} plus the remainder.",
                f"Try splitting {dividend} = {ten_part} + {rem}.",
                f"{ten_part} ÷ {divisor} = 10, and {rem} ÷ {divisor} = {rem // divisor}.",
            ]
            explanation = f"{dividend} ÷ {divisor} = ({ten_part} ÷ {divisor}) + ({rem} ÷ {divisor}) = 10 + {rem // divisor} = {ans}."
        else:
            a = rng.randint(6, 12)
            b = rng.randint(6, 12)
            product = a * b
            stem = f"Find the missing number:  {product} ÷ ? = {a}"
            ans = b
            hints = [
                f"If {product} ÷ ? = {a}, then ? × {a} = {product}.",
                rule,
                f"Divide {product} by {a} to find the missing divisor.",
            ]
            explanation = f"Because {a} × {b} = {product}, {product} ÷ {b} = {a}."

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="maths",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="numeric",
        prompt=[TextBlock(content=stem)],
        answer=str(ans),
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
    )
    validate_question(q)
    return q


def _number_line_svg(
    num_ticks: int, anchor1: tuple[int, str], anchor2: tuple[int, str], p_idx: int
) -> SvgBlock:
    """Horizontal number line with evenly spaced tick pointers, two anchor labels, and point P."""
    w, h = 360.0, 92.0
    x_start, x_end = 26.0, 334.0
    y_line = 36.0
    step_x = (x_end - x_start) / (num_ticks - 1)
    elems = [
        f'<svg viewBox="0 0 {w:.0f} {h:.0f}" xmlns="http://www.w3.org/2000/svg">',
        f'<rect x="2" y="2" width="{w - 4:.0f}" height="{h - 4:.0f}" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>',
        f'<line x1="{x_start - 10:.1f}" y1="{y_line:.1f}" x2="{x_end + 10:.1f}" y2="{y_line:.1f}" stroke="#64748b" stroke-width="2.6" stroke-linecap="round"/>',
    ]
    labels_by_idx = {anchor1[0]: anchor1[1], anchor2[0]: anchor2[1]}
    for i in range(num_ticks):
        x = x_start + i * step_x
        fill = "#0284c7" if i == p_idx else "#38bdf8"
        elems.append(
            f'<polygon points="{x - 5:.1f},{y_line - 6:.1f} {x + 5:.1f},{y_line - 6:.1f} {x:.1f},{y_line + 6:.1f}" fill="{fill}"/>'
        )
        if i in labels_by_idx:
            elems.append(
                f'<text x="{x:.1f}" y="{y_line + 28:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#1e293b">{labels_by_idx[i]}</text>'
            )
        if i == p_idx:
            elems.append(
                f'<text x="{x:.1f}" y="{y_line + 28:.1f}" text-anchor="middle" font-size="14" font-weight="800" fill="#0369a1">P</text>'
            )
    elems.append("</svg>")
    alt = (
        f"Number line with {num_ticks} evenly spaced marks: {anchor1[1]} at mark {anchor1[0] + 1}, "
        f"{anchor2[1]} at mark {anchor2[0] + 1}, and P at mark {p_idx + 1}"
    )
    return SvgBlock(view_box=f"0 0 {w:.0f} {h:.0f}", markup="".join(elems), alt_text=alt)


@register_generator("maths.place_value_rounding")
def gen_place_value_rounding(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.place_value_rounding"
    rule = "Look one digit to the right of the place you are rounding to—5 or more rounds up, 4 or less rounds down."
    metadata: dict[str, Any] = {}
    prompt_blocks: list[Any] = []

    if difficulty == 1:
        variant = rng.choice(["round_10_100", "round_10_100", "number_line", "thousand_more_less"])
        if variant == "number_line":
            step = rng.choice([10, 50, 100])
            num_ticks = 9
            i1, i2 = 1, 7  # 6 intervals
            base_val = rng.randint(1, 8) * step * 10 if step < 100 else rng.randint(2, 15) * 100
            v1 = base_val
            v2 = base_val + (i2 - i1) * step
            p_idx = rng.choice([2, 3, 4, 5, 6])
            ans = v1 + (p_idx - i1) * step
            steps_from_v1 = p_idx - i1
            svg = _number_line_svg(num_ticks, (i1, f"{v1:,}"), (i2, f"{v2:,}"), p_idx)
            stem = "What number does point P represent on this number line?"
            prompt_blocks = [TextBlock(content=stem), svg]
            distractors = [
                (f"{v1 + steps_from_v1:,}", "number_line_interval_error"),
                (f"{v1 + steps_from_v1 * 10:,}", "number_line_interval_error"),
                (f"{ans + step:,}", "number_line_interval_error"),
                (f"{max(0, ans - step):,}", "number_line_interval_error"),
                (f"{ans + 2 * step:,}", "number_line_interval_error"),
                (f"{v1 + steps_from_v1 * (step // 2 if step >= 20 else 5):,}", "number_line_interval_error"),
            ]
            hints = [
                f"Count the equal gaps between {v1:,} and {v2:,}—there are {i2 - i1} gaps.",
                f"Divide the difference ({v2 - v1:,}) by {i2 - i1} to find what each gap is worth ({step:,}).",
                f"Count forward {steps_from_v1} step{'s' if steps_from_v1 != 1 else ''} of {step:,} from {v1:,}.",
            ]
            explanation = f"There are {i2 - i1} equal intervals across {v2 - v1:,}, so each step is {step:,}. Point P is {steps_from_v1} steps past {v1:,}: {ans:,}."
            options, ans_id = build_text_mcq(rng, f"{ans:,}", distractors, count=5)
        elif variant == "thousand_more_less":
            num = rng.randint(1500, 8450)
            is_more = rng.random() < 0.5
            ans = num + 1000 if is_more else num - 1000
            word = "more" if is_more else "less"
            stem = f"What number is 1,000 {word} than {num:,}?"
            distractors = [
                (f"{num - 1000 if is_more else num + 1000:,}", "wrong_operation_add_sub"),
                (f"{num + 100 if is_more else num - 100:,}", "rounded_wrong_place"),
                (f"{num + 10 if is_more else num - 10:,}", "rounded_wrong_place"),
                (f"{ans + 100:,}", "rounded_wrong_place"),
                (f"{max(0, ans - 100):,}", "rounded_wrong_place"),
            ]
            hints = [
                "Only the thousands digit changes when finding 1,000 more or less.",
                f"Find the thousands digit in {num:,} ({num // 1000}).",
                f"{'Add 1 to' if is_more else 'Subtract 1 from'} the thousands digit while keeping the hundreds, tens, and ones the same.",
            ]
            explanation = f"1,000 {word} than {num:,} is {ans:,}."
            options, ans_id = build_text_mcq(rng, f"{ans:,}", distractors, count=5)
        else:
            place = rng.choice([10, 100])
            num = rng.randint(120, 4890)
            while num % place == 0:
                num += 3
            lower = (num // place) * place
            upper = lower + place
            rem = num % place
            ans = upper if rem >= place // 2 else lower
            wrong_dir = lower if ans == upper else upper
            other_place = 100 if place == 10 else 10
            wrong_place = ((num + other_place // 2) // other_place) * other_place
            stem = f"Round {num:,} to the nearest {place}."
            distractors = [
                (f"{wrong_dir:,}", "rounded_wrong_direction"),
                (f"{wrong_place:,}", "rounded_wrong_place"),
                (f"{ans + place:,}", "rounded_wrong_direction"),
                (f"{max(0, ans - place):,}", "rounded_wrong_direction"),
                (f"{ans + 2 * place:,}", "rounded_wrong_place"),
                (f"{ans + 3 * place:,}", "rounded_wrong_place"),
                (f"{max(0, ans - 2 * place):,}", "rounded_wrong_direction"),
            ]
            hints = [
                f"Find the two multiples of {place} that {num:,} sits between: {lower:,} and {upper:,}.",
                rule,
                f"Look at the digit just to the right of the {place}s column to decide whether to round up or down.",
            ]
            digit_name = "ones" if place == 10 else "tens"
            check_digit = rem // (place // 10)
            direction = "up" if ans == upper else "down"
            explanation = (
                f"{num:,} lies between {lower:,} and {upper:,}. The {digit_name} digit is {check_digit}, "
                f"so it rounds {direction} to {ans:,}."
            )
            options, ans_id = build_text_mcq(rng, f"{ans:,}", distractors, count=5)
    elif difficulty == 2:
        variant = rng.choice(["roman", "round_1000", "number_line_large", "flex_partition"])
        if variant == "roman":
            # Roman numerals (Year 4 NC: up to 100)
            val = rng.choice([14, 19, 24, 29, 34, 39, 44, 49, 54, 59, 64, 69, 74, 79, 84, 89, 94, 99])
            roman = _int_to_roman(val)
            stem = f"Which number is written as the Roman numeral {roman}?"
            distractors = [
                (str(val + 2), "roman_numeral_order"),
                (str(val - 2), "roman_numeral_order"),
                (str(val + 10), "roman_numeral_order"),
                (str(max(1, val - 10)), "roman_numeral_order"),
                (str(val + 5), "roman_numeral_order"),
            ]
            hints = [
                "Remember: I = 1, V = 5, X = 10, L = 50, C = 100.",
                "When a smaller symbol comes before a larger one (like IV or XL), subtract it.",
                f"Break {roman} into tens and ones, then add the parts together.",
            ]
            explanation = f"The Roman numeral {roman} equals {val}."
            options, ans_id = build_text_mcq(rng, str(val), distractors, count=5)
        elif variant == "number_line_large":
            step = rng.choice([250, 500, 1000])
            num_ticks = 11
            i1, i2 = 2, 8  # 6 intervals
            if step == 1000:
                v1 = rng.choice([1500, 2500, 3500, 1200, 2200, 3100])
            elif step == 500:
                v1 = rng.randint(2, 10) * 500
            else:
                v1 = rng.randint(4, 20) * 250
            v2 = v1 + (i2 - i1) * step  # strictly < 10,000
            p_idx = rng.choice([3, 4, 5, 6, 7])
            steps_from_v1 = p_idx - i1
            ans = v1 + steps_from_v1 * step
            svg = _number_line_svg(num_ticks, (i1, f"{v1:,}"), (i2, f"{v2:,}"), p_idx)
            stem = "What number does point P represent on this number line?"
            prompt_blocks = [TextBlock(content=stem), svg]
            distractors = [
                (f"{v1 + steps_from_v1:,}", "number_line_interval_error"),
                (f"{v1 + steps_from_v1 * 10:,}", "number_line_interval_error"),
                (f"{v1 + steps_from_v1 * 100:,}", "number_line_interval_error"),
                (f"{ans - step:,}", "number_line_interval_error"),
                (f"{ans + step:,}", "number_line_interval_error"),
                (f"{v1 + steps_from_v1 * (step // 2):,}", "number_line_interval_error"),
            ]
            hints = [
                f"Count the equal intervals between {v1:,} and {v2:,} ({i2 - i1} intervals).",
                f"Work out ({v2:,} − {v1:,}) ÷ {i2 - i1} to find the value of one interval ({step:,}).",
                f"Point P is {steps_from_v1} intervals past {v1:,}, so add {steps_from_v1} × {step:,}.",
            ]
            explanation = (
                f"From {v1:,} to {v2:,} is {v2 - v1:,} across {i2 - i1} equal intervals, so each interval is {step:,}. "
                f"Point P is {steps_from_v1} intervals after {v1:,}: {v1:,} + {steps_from_v1 * step:,} = {ans:,}."
            )
            options, ans_id = build_text_mcq(rng, f"{ans:,}", distractors, count=5)
        elif variant == "flex_partition":
            # White Rose Y4 flexible partitioning, e.g. 4,320 = 3,000 + ? + 20
            th = rng.randint(2, 8)
            h = rng.randint(1, 8)
            t = rng.randint(1, 9)
            num = th * 1000 + h * 100 + t * 10
            given_th = (th - 1) * 1000
            given_t = t * 10
            ans = 1000 + h * 100
            stem = f"Complete the flexible partitioning:  {num:,} = {given_th:,} + ? + {given_t}"
            distractors = [
                (f"{h * 100:,}", "rounded_wrong_place"),
                (f"{ans + 1000:,}", "rounded_wrong_place"),
                (f"{ans + 100:,}", "column_regrouping_error"),
                (f"{ans - 100:,}", "column_regrouping_error"),
                (f"{1000 + h * 10:,}", "rounded_wrong_place"),
            ]
            hints = [
                f"Add the parts you already have: {given_th:,} + {given_t} = {given_th + given_t:,}.",
                f"Subtract {given_th + given_t:,} from {num:,} to find the missing part.",
                f"Notice {given_th:,} is 1,000 less than {th * 1000:,}, so that extra 1,000 joins the {h * 100} hundreds!",
            ]
            explanation = f"{given_th:,} + {ans:,} + {given_t} = {num:,} (1,000 was regrouped into {ans:,})."
            options, ans_id = build_text_mcq(rng, f"{ans:,}", distractors, count=5)
        else:
            place = 1000
            num = rng.randint(1200, 9499)
            while num % 1000 == 0:
                num += 150
            lower = (num // 1000) * 1000
            upper = lower + 1000
            rem = num % 1000
            ans = upper if rem >= 500 else lower
            wrong_dir = lower if ans == upper else upper
            wrong_hundred = ((num + 50) // 100) * 100
            stem = f"Round {num:,} to the nearest 1,000."
            distractors = [
                (f"{wrong_dir:,}", "rounded_wrong_direction"),
                (f"{wrong_hundred:,}", "rounded_wrong_place"),
                (f"{ans + 1000:,}", "rounded_wrong_direction"),
                (f"{max(0, ans - 1000):,}", "rounded_wrong_direction"),
                (f"{lower + 500:,}", "rounded_wrong_place"),
                (f"{ans + 2000:,}", "rounded_wrong_direction"),
                (f"{ans + 100:,}", "rounded_wrong_place"),
            ]
            hints = [
                f"{num:,} is between {lower:,} and {upper:,}.",
                rule,
                f"Check the hundreds digit ({(num // 100) % 10}): 5 or more rounds up to {upper:,}.",
            ]
            explanation = f"The hundreds digit of {num:,} is {(num // 100) % 10}, so rounding to the nearest 1,000 gives {ans:,}."
            options, ans_id = build_text_mcq(rng, f"{ans:,}", distractors, count=5)
    else:
        variant = rng.choice(["negatives", "negative_number_line", "place_value_100k"])
        if variant == "negatives":
            start = rng.randint(2, 9)
            drop = rng.randint(start + 2, start + 11)
            ans = start - drop
            stem = f"The temperature in Edinburgh is {start}°C at midday. By midnight it drops by {drop}°C. What is the midnight temperature?"
            distractors = [
                (f"{abs(ans)}°C", "rounded_wrong_direction"),
                (f"{ans - 1}°C", "rounded_wrong_direction"),
                (f"{ans + 1}°C", "rounded_wrong_direction"),
                (f"{start + drop}°C", "wrong_operation_add_sub"),
                (f"{-(start + drop)}°C", "wrong_operation_add_sub"),
            ]
            hints = [
                f"Count down from {start}°C to 0°C first—that uses up {start}°C of the drop.",
                "Going below 0°C gives negative numbers.",
                f"After reaching 0°C, you still need to drop {drop - start}°C further.",
            ]
            explanation = f"{start} − {drop} = {ans}°C (drop {start}°C to 0°C, then {drop - start}°C below zero)."
            options, ans_id = build_text_mcq(rng, f"{ans}°C", distractors, count=5)
        elif variant == "negative_number_line":
            step = rng.choice([2, 3, 4, 5])
            num_ticks = 9
            i1, i2 = 1, 7  # 6 intervals
            v1 = -rng.choice([2, 3, 4]) * step
            v2 = v1 + (i2 - i1) * step  # strictly positive!
            p_idx = rng.choice([0, 2, 3, 4, 5, 6])
            ans = v1 + (p_idx - i1) * step
            while ans == 0:
                p_idx = (p_idx + 1) % 6 + 1
                ans = v1 + (p_idx - i1) * step
            svg = _number_line_svg(num_ticks, (i1, str(v1)), (i2, str(v2)), p_idx)
            stem = "What number does point P represent on this number line?"
            prompt_blocks = [TextBlock(content=stem), svg]
            distractors = [
                (str(ans + step), "number_line_interval_error"),
                (str(ans - step), "number_line_interval_error"),
                (str(-ans), "rounded_wrong_direction"),
                (str(ans + 1), "number_line_interval_error"),
                (str(ans - 1), "number_line_interval_error"),
                (str(ans + 2 * step), "number_line_interval_error"),
            ]
            hints = [
                f"Find the total jump from {v1} up to {v2}: {v2 - v1} across {i2 - i1} equal gaps.",
                f"Each gap is worth {v2 - v1} ÷ {i2 - i1} = {step}.",
                f"Count in {step}s from {v1} (remembering to pass through 0!).",
            ]
            explanation = f"Each interval on the number line is {step}. Counting from {v1} to P lands on {ans}."
            options, ans_id = build_text_mcq(rng, str(ans), distractors, count=5)
        else:
            # 5-digit place value is Year 5 content.
            metadata["stretch_year"] = "Y5"
            digits = rng.sample(range(1, 10), 5)
            num = int("".join(str(d) for d in digits))
            idx = rng.choice([0, 1, 2])
            place_names = ["ten-thousands", "thousands", "hundreds"]
            place_vals = [10000, 1000, 100]
            digit = digits[idx]
            ans = digit * place_vals[idx]
            stem = f"What is the value of the digit {digit} in the number {num:,}?"
            distractors = [
                (f"{digit * place_vals[idx] // 10:,}", "rounded_wrong_place"),
                (f"{digit * place_vals[idx] * 10:,}", "rounded_wrong_place"),
                (f"{digit:,}", "rounded_wrong_place"),
                (f"{digit * 10:,}", "rounded_wrong_place"),
                (f"{digit * 1000:,}", "rounded_wrong_place"),
                (f"{digit * 10000:,}", "rounded_wrong_place"),
                (f"{digit * 100000:,}", "rounded_wrong_place"),
            ]
            hints = [
                f"Read {num:,} out loud column by column from the right (ones, tens, hundreds, thousands, ten-thousands).",
                "Each column is worth 10 times the column to its right.",
                f"The digit {digit} sits in the {place_names[idx]} column.",
            ]
            explanation = f"In {num:,}, the digit {digit} is in the {place_names[idx]} place, so its value is {ans:,}."
            options, ans_id = build_text_mcq(rng, f"{ans:,}", distractors, count=5)

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="maths",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=prompt_blocks or [TextBlock(content=stem)],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
        metadata=metadata,
    )
    validate_question(q)
    return q


@register_generator("maths.fractions_of_amounts")
def gen_fractions_of_amounts(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.fractions_of_amounts"
    rule = "Divide the whole amount by the bottom number (denominator), then multiply by the top number (numerator)."
    name = rng.choice(_NAMES)

    if difficulty == 1:
        denom = rng.choice([2, 3, 4, 5, 10])
        unit = rng.randint(3, 12)
        total = denom * unit
        num = 1
        ans = unit
        stem = f"Find 1/{denom} of {total}."
        hints = [
            f"Finding 1/{denom} means splitting {total} into {denom} equal groups.",
            rule,
            f"Work out {total} ÷ {denom}.",
        ]
        explanation = f"1/{denom} of {total} = {total} ÷ {denom} = {ans}."
    elif difficulty == 2:
        denom = rng.choice([3, 4, 5, 6, 8, 10])
        num = rng.randint(2, denom - 1)
        unit = rng.randint(3, 11)
        total = denom * unit
        ans = unit * num
        stem = f"Work out {num}/{denom} of {total}."
        hints = [
            f"First find 1/{denom} of {total} by dividing by {denom}.",
            rule,
            f"{total} ÷ {denom} = {unit}. Now multiply {unit} by {num}.",
        ]
        explanation = f"1/{denom} of {total} is {unit}, so {num}/{denom} of {total} is {unit} × {num} = {ans}."
    else:
        denom = rng.choice([4, 5, 6, 8, 9])
        num = rng.randint(2, denom - 2)
        unit = rng.randint(4, 12)
        total = denom * unit
        used = unit * num
        ans = total - used
        stem = (
            f"{name} has {total} stickers and gives {num}/{denom} of them to friends. "
            f"How many stickers does {name} have left?"
        )
        hints = [
            f"First find {num}/{denom} of {total}, or work out what fraction is left ({denom - num}/{denom}).",
            rule,
            f"1/{denom} of {total} is {unit}, so {name} gave away {num} × {unit} = {used} stickers.",
        ]
        explanation = f"{num}/{denom} of {total} is {used}. Subtracting from {total} leaves {total} − {used} = {ans} stickers."

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="maths",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="numeric",
        prompt=[TextBlock(content=stem)],
        answer=str(ans),
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
    )
    validate_question(q)
    return q


def _fmt_12h(total_mins: int) -> str:
    total_mins %= 24 * 60
    h24, m = divmod(total_mins, 60)
    suffix = "am" if h24 < 12 else "pm"
    h12 = h24 % 12
    if h12 == 0:
        h12 = 12
    return f"{h12}:{m:02d} {suffix}"


def _fmt_24h(total_mins: int) -> str:
    total_mins %= 24 * 60
    h24, m = divmod(total_mins, 60)
    return f"{h24:02d}:{m:02d}"


def _analogue_clock_svg(hour_12: int, minute: int) -> SvgBlock:
    """Clean analogue clock face with numbered hours, minute ticks, and accurate hands."""
    cx, cy, r = 80.0, 80.0, 68.0
    elems = [
        '<svg viewBox="0 0 160 160" xmlns="http://www.w3.org/2000/svg">',
        f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}" fill="#ffffff" stroke="#1e293b" stroke-width="3"/>',
    ]
    for m in range(60):
        ang = math.radians(m * 6 - 90)
        is_hr = m % 5 == 0
        r_in = r - (8 if is_hr else 4)
        x1, y1 = cx + r_in * math.cos(ang), cy + r_in * math.sin(ang)
        x2, y2 = cx + (r - 1.5) * math.cos(ang), cy + (r - 1.5) * math.sin(ang)
        sw = "2" if is_hr else "1"
        col = "#1e293b" if is_hr else "#94a3b8"
        elems.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}"/>')
    for hr in range(1, 13):
        ang = math.radians(hr * 30 - 90)
        tx = cx + (r - 18) * math.cos(ang)
        ty = cy + (r - 18) * math.sin(ang) + 4
        elems.append(
            f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#1e293b">{hr}</text>'
        )
    # Hour hand (short, thick) and minute hand (long, thinner)
    hr_ang = math.radians(((hour_12 % 12) + minute / 60.0) * 30 - 90)
    min_ang = math.radians(minute * 6 - 90)
    hx, hy = cx + 34 * math.cos(hr_ang), cy + 34 * math.sin(hr_ang)
    mx, my = cx + 50 * math.cos(min_ang), cy + 50 * math.sin(min_ang)
    elems.append(f'<line x1="{cx:.0f}" y1="{cy:.0f}" x2="{hx:.1f}" y2="{hy:.1f}" stroke="#1e293b" stroke-width="4.5" stroke-linecap="round"/>')
    elems.append(f'<line x1="{cx:.0f}" y1="{cy:.0f}" x2="{mx:.1f}" y2="{my:.1f}" stroke="#0284c7" stroke-width="2.8" stroke-linecap="round"/>')
    elems.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="4" fill="#1e293b"/>')
    elems.append("</svg>")
    return SvgBlock(
        view_box="0 0 160 160",
        markup="".join(elems),
        alt_text=f"Analogue clock showing hour hand past {hour_12} and minute hand at {minute:02d} minutes",
    )


@register_generator("maths.elapsed_time")
def gen_elapsed_time(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.elapsed_time"
    rule = "Remember there are 60 minutes in an hour—jump to the next full hour first, then add the leftover minutes."
    prompt_blocks: list[Any] = []

    if difficulty == 1:
        if rng.random() < 0.4:
            hr = rng.randint(1, 11)
            minute = rng.choice([5, 10, 15, 20, 25, 35, 40, 45, 50, 55])
            period = rng.choice(["morning", "afternoon"])
            h24 = hr if period == "morning" else hr + 12
            total_m = h24 * 60 + minute
            ans_str = _fmt_12h(total_m)
            svg = _analogue_clock_svg(hr, minute)
            stem = f"This clock shows a time in the {period}. What time is shown on a 12-hour digital clock?"
            prompt_blocks = [TextBlock(content=stem), svg]
            distractors = [
                (_fmt_12h(total_m + 12 * 60), "am_pm_confusion"),
                (_fmt_12h((h24 + 1) * 60 + minute), "analogue_clock_hand_error"),
                (_fmt_12h(h24 * 60 + ((minute + 5) % 60)), "analogue_clock_hand_error"),
                (_fmt_12h(h24 * 60 + (60 - minute)), "analogue_clock_hand_error"),
                (_fmt_12h(max(0, h24 - 1) * 60 + minute), "analogue_clock_hand_error"),
            ]
            hints = [
                "The shorter dark hand shows the hour; the longer blue hand shows the minutes.",
                "Count in 5s around the clock from 12 to read the blue minute hand.",
                f"Since it is the {period}, use {'am' if period == 'morning' else 'pm'}.",
            ]
            explanation = f"The hour hand is past {hr} and the minute hand points to {minute} minutes past, giving {ans_str}."
        else:
            start_h = rng.randint(8, 11)
            start_m = rng.choice([0, 5, 10, 15, 20, 25, 30])
            dur = rng.choice([15, 20, 25, 30, 35, 40, 45])
            start_total = start_h * 60 + start_m
            end_total = start_total + dur
            ans_str = _fmt_12h(end_total)
            stem = f"A violin lesson starts at {_fmt_12h(start_total)} and lasts {dur} minutes. What time does it finish?"
            distractors = [
                (_fmt_12h(start_total - dur), "elapsed_time_direction"),
                (_fmt_12h(end_total + 10), "base_100_time_error"),
                (_fmt_12h(end_total - 10), "base_100_time_error"),
                (_fmt_12h(end_total + 60), "base_100_time_error"),
                (_fmt_12h(end_total + 15), "base_100_time_error"),
            ]
            hints = [
                f"Start at {_fmt_12h(start_total)} and count forward {dur} minutes.",
                rule,
                f"Add {min(dur, 60 - start_m)} minutes first to reach the next hour if needed.",
            ]
            explanation = f"Adding {dur} minutes to {_fmt_12h(start_total)} reaches {ans_str}."
    elif difficulty == 2:
        if rng.random() < 0.4:
            hr = rng.randint(1, 10)
            minute = rng.choice([5, 10, 15, 20, 25, 35, 40, 45, 50, 55])
            h24 = hr + 12  # afternoon/evening 13:xx to 22:xx
            total_m = h24 * 60 + minute
            ans_str = _fmt_24h(total_m)
            svg = _analogue_clock_svg(hr, minute)
            period = "afternoon" if hr <= 5 else "evening"
            stem = f"This clock shows a time in the {period}. Write this time using the 24-hour clock."
            prompt_blocks = [TextBlock(content=stem), svg]
            distractors = [
                (_fmt_24h(hr * 60 + minute), "am_pm_confusion"),
                (_fmt_24h((h24 + 1) * 60 + minute), "analogue_clock_hand_error"),
                (_fmt_24h((h24 - 1) * 60 + minute), "analogue_clock_hand_error"),
                (_fmt_24h(h24 * 60 + (60 - minute)), "analogue_clock_hand_error"),
                (_fmt_24h((h24 + 2) * 60 + minute), "analogue_clock_hand_error"),
            ]
            hints = [
                "Read the hour from the shorter dark hand and the minutes from the longer blue hand.",
                "For afternoon or evening times (pm), add 12 to the hour to convert to 24-hour time.",
                f"{hr} + 12 = {h24}, with {minute:02d} minutes past the hour.",
            ]
            explanation = f"The clock shows {hr}:{minute:02d} pm. Adding 12 to the hour gives {ans_str} in 24-hour time."
        else:
            start_h = rng.choice([10, 11, 13, 14])
            start_m = rng.choice([25, 35, 40, 45, 50])
            dur_h = rng.choice([1, 2])
            dur_m = rng.choice([20, 25, 30, 35, 45])
            dur = dur_h * 60 + dur_m
            start_total = start_h * 60 + start_m
            end_total = start_total + dur
            ans_str = _fmt_12h(end_total)
            wrong_ampm = _fmt_12h(end_total + 12 * 60)
            stem = (
                f"A coach leaves at {_fmt_12h(start_total)} and the journey takes "
                f"{dur_h} hour{'s' if dur_h > 1 else ''} and {dur_m} minutes. What time does it arrive?"
            )
            distractors = [
                (wrong_ampm, "am_pm_confusion"),
                (_fmt_12h(end_total - 40), "base_100_time_error"),
                (_fmt_12h(end_total + 15), "base_100_time_error"),
                (_fmt_12h(start_total - dur), "elapsed_time_direction"),
                (_fmt_12h(end_total - 15), "base_100_time_error"),
            ]
            hints = [
                f"First add {dur_h} hour{'s' if dur_h > 1 else ''} to {_fmt_12h(start_total)} (watch for am switching to pm at 12:00).",
                rule,
                f"After adding the hour(s), add {60 - start_m} minutes to reach the next o'clock, then the rest.",
            ]
            explanation = f"{_fmt_12h(start_total)} + {dur_h}h {dur_m}m = {ans_str}."
    else:
        start_h = rng.randint(13, 17)
        start_m = rng.choice([15, 25, 35, 45, 50])
        leg1 = rng.choice([25, 35, 40, 45])
        wait = rng.choice([10, 15, 20])
        leg2 = rng.choice([30, 40, 50, 55])
        start_total = start_h * 60 + start_m
        total_dur = leg1 + wait + leg2
        end_total = start_total + total_dur
        ans_str = _fmt_24h(end_total)
        stem = (
            f"A train departs at {_fmt_24h(start_total)} (24-hour clock). The first leg takes {leg1} minutes, "
            f"there is a {wait}-minute stop, and the second leg takes {leg2} minutes. "
            f"What time does the train arrive in 24-hour time?"
        )
        distractors = [
            (_fmt_24h(end_total - wait), "forgot_second_step"),
            (_fmt_24h(end_total + 10), "base_100_time_error"),
            (_fmt_24h(end_total - 10), "base_100_time_error"),
            (_fmt_24h(end_total + 60), "base_100_time_error"),
            (_fmt_24h(end_total + 15), "base_100_time_error"),
            (_fmt_24h(end_total - 15), "base_100_time_error"),
            (_fmt_24h(end_total + 25), "base_100_time_error"),
        ]
        hints = [
            f"Add all three durations together first: {leg1} + {wait} + {leg2} minutes.",
            rule,
            f"Total journey time is {total_dur} minutes ({total_dur // 60}h {total_dur % 60}m). Add that to {_fmt_24h(start_total)}.",
        ]
        explanation = f"Total time = {leg1} + {wait} + {leg2} = {total_dur} minutes ({total_dur // 60}h {total_dur % 60}m). {_fmt_24h(start_total)} + {total_dur // 60}h {total_dur % 60}m = {ans_str}."

    options, ans_id = build_text_mcq(rng, ans_str, distractors, count=5)
    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="maths",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=prompt_blocks or [TextBlock(content=stem)],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
    )
    validate_question(q)
    return q


def _rect_svg(width_label: str, height_label: str) -> SvgBlock:
    markup = (
        '<svg viewBox="0 0 240 150" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="45" y="34" width="145" height="82" fill="#e0f2fe" stroke="#1e293b" stroke-width="2.5" rx="2"/>'
        f'<text x="117" y="24" text-anchor="middle" font-size="15" font-weight="600" fill="#1e293b">{width_label}</text>'
        f'<text x="206" y="80" text-anchor="middle" font-size="15" font-weight="600" fill="#1e293b">{height_label}</text>'
        "</svg>"
    )
    return SvgBlock(
        view_box="0 0 240 150",
        markup=markup,
        alt_text=f"Rectangle labelled {width_label} wide and {height_label} tall",
    )


def _l_shape_svg(w_top: int, w_total: int, h_left: int, h_right: int) -> SvgBlock:
    # Draw clean L-shape (not to scale) with 4 labelled outer dimensions
    markup = (
        '<svg viewBox="0 0 260 175" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M 48 30 L 128 30 L 128 84 L 208 84 L 208 136 L 48 136 Z" '
        'fill="#fef3c7" stroke="#1e293b" stroke-width="2.5" stroke-linejoin="round"/>'
        f'<text x="88" y="22" text-anchor="middle" font-size="14" font-weight="600" fill="#1e293b">{w_top} cm</text>'
        f'<text x="24" y="88" text-anchor="middle" font-size="14" font-weight="600" fill="#1e293b">{h_left} cm</text>'
        f'<text x="232" y="114" text-anchor="middle" font-size="14" font-weight="600" fill="#1e293b">{h_right} cm</text>'
        f'<text x="128" y="158" text-anchor="middle" font-size="14" font-weight="600" fill="#1e293b">{w_total} cm</text>'
        "</svg>"
    )
    return SvgBlock(
        view_box="0 0 260 175",
        markup=markup,
        alt_text=f"L-shaped figure with top {w_top} cm, left {h_left} cm, right {h_right} cm, bottom {w_total} cm",
    )


def _grid_area_svg(width: int, height: int, cut_w: int, cut_h: int) -> SvgBlock:
    """Rectilinear shape drawn as 1 cm squares; an optional top-right cut_w x cut_h block is removed."""
    cell = 22
    ox, oy = 20, 16
    squares: list[str] = []
    for row in range(height):
        for col in range(width):
            if cut_w and col >= width - cut_w and row < cut_h:
                continue
            squares.append(
                f'<rect x="{ox + col * cell}" y="{oy + row * cell}" width="{cell}" height="{cell}" '
                'fill="#e0f2fe" stroke="#1e293b" stroke-width="1.5"/>'
            )
    vb_w = ox * 2 + width * cell
    vb_h = oy * 2 + height * cell
    view_box = f"0 0 {vb_w} {vb_h}"
    markup = f'<svg viewBox="{view_box}" xmlns="http://www.w3.org/2000/svg">' + "".join(squares) + "</svg>"
    return SvgBlock(view_box=view_box, markup=markup, alt_text="Shape made of 1 cm squares on a grid")


@register_generator("maths.perimeter_area")
def gen_perimeter_area(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.perimeter_area"
    rule = "Perimeter is the total distance around the outside; area is the space inside, measured in squares."
    metadata: dict[str, Any] = {}

    if difficulty == 1:
        ask = rng.choice(["perimeter", "count_squares"])
        if ask == "perimeter":
            length = rng.randint(5, 14)
            width = rng.randint(2, length - 1)
            svg = _rect_svg(f"{length} cm", f"{width} cm")
            ans = 2 * (length + width)
            unit = "cm"
            stem = "Calculate the perimeter of this rectangle (diagram not to scale)."
            hints = [
                "A rectangle has 4 sides—opposite sides are equal.",
                rule,
                f"Add all four sides: {length} + {width} + {length} + {width}.",
            ]
            explanation = f"Perimeter = {length} + {width} + {length} + {width} = {ans} cm."
        else:
            width = rng.randint(3, 8)
            height = rng.randint(2, 5)
            cut = rng.random() < 0.5 and width >= 4 and height >= 3
            cut_w = rng.randint(1, width - 2) if cut else 0
            cut_h = rng.randint(1, height - 1) if cut else 0
            svg = _grid_area_svg(width, height, cut_w, cut_h)
            ans = width * height - cut_w * cut_h
            unit = "cm²"
            stem = "Each small square is 1 cm². What is the area of this shape?"
            hints = [
                "Area is the number of squares that cover the shape.",
                rule,
                "Count the squares in each row, then add the rows together.",
            ]
            explanation = f"The shape covers {ans} squares, so its area is {ans} cm²."
    elif difficulty == 2:
        ask = rng.choice(["missing_from_perimeter", "l_perimeter"])
        if ask == "missing_from_perimeter":
            length = rng.randint(6, 15)
            width = rng.randint(3, 10)
            svg = _rect_svg(f"{length} cm", "? cm")
            unit = "cm"
            perim = 2 * (length + width)
            ans = width
            stem = f"This rectangle has a perimeter of {perim} cm and length {length} cm. What is the missing width?"
            hints = [
                "Half of the perimeter equals one length plus one width.",
                rule,
                f"Half of {perim} cm is {perim // 2} cm. Now subtract {length} cm.",
            ]
            explanation = f"Half perimeter = {perim // 2} cm; width = {perim // 2} − {length} = {ans} cm."
        else:
            w_top = rng.randint(3, 7)
            w_right = rng.randint(3, 7)
            w_total = w_top + w_right
            h_right = rng.randint(3, 6)
            h_upper = rng.randint(3, 6)
            h_left = h_right + h_upper
            svg = _l_shape_svg(w_top, w_total, h_left, h_right)
            ans = 2 * (w_total + h_left)
            unit = "cm"
            stem = "Calculate the total perimeter of this L-shaped figure (diagram not to scale)."
            hints = [
                "First find the two unlabelled inner edges before adding all six sides.",
                "Notice the horizontal steps add up to the bottom length, and the vertical steps add up to the left height!",
                f"Inner vertical edge = {h_left} − {h_right} = {h_upper} cm; inner horizontal edge = {w_total} − {w_top} = {w_right} cm.",
            ]
            explanation = (
                f"All six sides: {w_top} + {h_upper} + {w_right} + {h_right} + {w_total} + {h_left} = {ans} cm."
            )
    else:
        # Area by formula (length × width) is Year 5 content.
        metadata["stretch_year"] = "Y5"
        ask = rng.choice(["rect_area", "missing_from_area", "l_area"])
        if ask == "rect_area":
            length = rng.randint(5, 14)
            width = rng.randint(2, length - 1)
            svg = _rect_svg(f"{length} cm", f"{width} cm")
            ans = length * width
            unit = "cm²"
            stem = "Calculate the area of this rectangle (diagram not to scale)."
            hints = [
                "Area measures how many 1 cm squares fit inside the rectangle.",
                rule,
                f"Multiply length by width: {length} × {width}.",
            ]
            explanation = f"Area = {length} × {width} = {ans} cm²."
        elif ask == "missing_from_area":
            length = rng.randint(6, 15)
            width = rng.randint(3, 10)
            svg = _rect_svg(f"{length} cm", "? cm")
            unit = "cm"
            area = length * width
            ans = width
            stem = f"This rectangle has an area of {area} cm² and length {length} cm. What is the missing width?"
            hints = [
                "Area = length × width, so use division to find the missing side.",
                rule,
                f"Work out {area} ÷ {length}.",
            ]
            explanation = f"Width = area ÷ length = {area} ÷ {length} = {ans} cm."
        else:
            w_top = rng.randint(3, 7)
            w_right = rng.randint(3, 7)
            w_total = w_top + w_right
            h_right = rng.randint(3, 6)
            h_upper = rng.randint(3, 6)
            h_left = h_right + h_upper
            svg = _l_shape_svg(w_top, w_total, h_left, h_right)
            ans = w_top * h_left + w_right * h_right
            unit = "cm²"
            stem = "Calculate the total area of this L-shaped figure (diagram not to scale)."
            hints = [
                "Split the L-shape into two tidy rectangles—a tall left rectangle and a shorter right rectangle.",
                rule,
                f"Left rectangle is {w_top} × {h_left} = {w_top * h_left} cm²; right rectangle is ({w_total} − {w_top}) × {h_right}.",
            ]
            explanation = (
                f"Left part = {w_top} × {h_left} = {w_top * h_left} cm². "
                f"Right part = {w_right} × {h_right} = {w_right * h_right} cm². "
                f"Total area = {ans} cm²."
            )

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="maths",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="numeric",
        prompt=[TextBlock(content=stem), svg],
        answer=str(ans),
        unit_label=unit,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
        metadata=metadata,
    )
    validate_question(q)
    return q


@register_generator("maths.money_word_problems")
def gen_money_word_problems(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.money_word_problems"
    rule = "Remember £1 equals 100p—work out the total cost first, then subtract from what you paid to find the change."
    name = rng.choice(_NAMES)

    if difficulty == 1:
        item1_p = rng.choice([45, 65, 75, 85, 95, 115, 125, 135])
        item2_p = rng.choice([30, 40, 50, 60, 70, 80])
        total_p = item1_p + item2_p
        paid_p = 500
        change_p = paid_p - total_p
        ans_pounds = f"{change_p / 100:.2f}"
        stem = (
            f"{name} buys a notebook for £{item1_p / 100:.2f} and a pencil for {item2_p}p. "
            f"How much change in pounds (£) does {name} get from a £5 note?"
        )
        hints = [
            f"Convert {item2_p}p to £0.{item2_p:02d} (or convert everything into pence).",
            rule,
            f"Total cost = {item1_p}p + {item2_p}p = {total_p}p (£{total_p / 100:.2f}). Now subtract from £5.00.",
        ]
        explanation = f"Total cost = £{total_p / 100:.2f}. Change from £5.00 = £{ans_pounds}."
        accepted = [f"£{ans_pounds}", f"{change_p}p"]
        unit = "£"
        answer = ans_pounds
    elif difficulty == 2:
        qty = rng.randint(2, 4)
        unit_p = rng.choice([125, 135, 145, 160, 175, 185, 195])
        extra_p = rng.choice([65, 75, 85, 95, 110])
        total_p = qty * unit_p + extra_p
        paid_p = 1000
        change_p = paid_p - total_p
        ans_pounds = f"{change_p / 100:.2f}"
        stem = (
            f"{name} buys {qty} comic books at £{unit_p / 100:.2f} each and a bookmark for {extra_p}p. "
            f"How much change in pounds (£) does {name} receive from a £10 note?"
        )
        hints = [
            f"First multiply £{unit_p / 100:.2f} by {qty} to find the cost of the comics.",
            rule,
            f"The {qty} comics cost £{(qty * unit_p) / 100:.2f}; add {extra_p}p, then subtract from £10.00.",
        ]
        explanation = (
            f"{qty} × £{unit_p / 100:.2f} = £{(qty * unit_p) / 100:.2f}. "
            f"Plus £{extra_p / 100:.2f} = £{total_p / 100:.2f}. "
            f"Change from £10.00 = £{ans_pounds}."
        )
        accepted = [f"£{ans_pounds}", f"{change_p}p"]
        unit = "£"
        answer = ans_pounds
    else:
        pack_size = rng.choice([3, 4, 5])
        single_p = rng.choice([65, 75, 80, 85, 90, 95])
        saving_per_pack = rng.choice([35, 45, 50, 60, 75])
        pack_p = pack_size * single_p - saving_per_pack
        packs = rng.choice([2, 3])
        total_items = pack_size * packs
        ans_p = saving_per_pack * packs
        ans_pounds = f"{ans_p / 100:.2f}"
        stem = (
            f"At the stationery shop, one gel pen costs {single_p}p, or a pack of {pack_size} pens costs £{pack_p / 100:.2f}. "
            f"How much money in pounds (£) does {name} save by buying {total_items} pens in packs instead of singly?"
        )
        hints = [
            f"Work out how many packs of {pack_size} make {total_items} pens ({packs} packs).",
            "Compare the cost of buying one pack versus buying those pens individually.",
            f"Buying {pack_size} pens singly costs {pack_size * single_p}p (£{(pack_size * single_p) / 100:.2f}), which saves {saving_per_pack}p per pack.",
        ]
        explanation = (
            f"One pack saves {pack_size * single_p}p − {pack_p}p = {saving_per_pack}p. "
            f"For {packs} packs ({total_items} pens), total saving = {packs} × {saving_per_pack}p = £{ans_pounds}."
        )
        accepted = [f"£{ans_pounds}", f"{ans_p}p"]
        unit = "£"
        answer = ans_pounds

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="maths",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="numeric",
        prompt=[TextBlock(content=stem)],
        answer=answer,
        accepted_answers=accepted,
        unit_label=unit,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
    )
    validate_question(q)
    return q
