import random
from typing import Any

from app.generators.base import (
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
        a = rng.randint(6, 12)
        b = rng.randint(3, 12)
        product = a * b
        variant = rng.choice(["div", "missing_factor", "mul"])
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
        variant = rng.choice(["two_digit_mul", "missing_div"])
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


@register_generator("maths.place_value_rounding")
def gen_place_value_rounding(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.place_value_rounding"
    rule = "Look one digit to the right of the place you are rounding to—5 or more rounds up, 4 or less rounds down."
    metadata: dict[str, Any] = {}

    if difficulty == 1:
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
        if rng.random() < 0.45:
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
        variant = rng.choice(["negatives", "place_value_100k"])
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
        prompt=[TextBlock(content=stem)],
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


@register_generator("maths.elapsed_time")
def gen_elapsed_time(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.elapsed_time"
    rule = "Remember there are 60 minutes in an hour—jump to the next full hour first, then add the leftover minutes."

    if difficulty == 1:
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
        prompt=[TextBlock(content=stem)],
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
