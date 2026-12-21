"""Phase 1b Year 4 Maths generators completing the DfE Year 4 programme of study:
- maths.four_operations
- maths.fractions_decimals
- maths.measures_conversion
- maths.shape_angles_symmetry
- maths.coordinates_translation
- maths.data_handling
"""
import math
import random
from typing import Any

from app.generators.base import build_text_mcq, deterministic_id, register_generator, validate_question
from app.schemas.question import Question, SvgBlock, TextBlock

_NAMES = [
    "Amira", "Oliver", "Maya", "Noah", "Priya", "Ethan", "Zara", "Leo",
    "Freya", "Tariq", "Isla", "Arthur", "Clara", "Sam", "Hannah", "Ben",
]


# ---------------------------------------------------------------------------
# 1. maths.four_operations
# ---------------------------------------------------------------------------

@register_generator("maths.four_operations")
def gen_four_operations(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.four_operations"
    rule = "Line up place-value columns carefully when adding, subtracting, or multiplying, and multiply group counts for combination problems."
    name = rng.choice(_NAMES)

    if difficulty == 1:
        variant = rng.choice(["add4", "sub4", "factor_pair"])
        if variant == "add4":
            a = rng.randint(1234, 4899)
            b = rng.randint(1111, 4699)
            ans = a + b
            stem = f"Use column addition to work out:  {a:,} + {b:,} ="
            hints = [
                "Line up the ones, tens, hundreds, and thousands columns carefully.",
                "Start adding from the ones column on the right, carrying tens into the next column.",
                f"In the ones column, {a % 10} + {b % 10} = {(a % 10) + (b % 10)}.",
            ]
            explanation = f"{a:,} + {b:,} = {ans:,}."
        elif variant == "sub4":
            b = rng.randint(1125, 4250)
            diff = rng.randint(1150, 4650)
            a = b + diff
            ans = diff
            stem = f"Use column subtraction to work out:  {a:,} − {b:,} ="
            hints = [
                "Line up the columns with the larger number on top.",
                "Start at the ones column—if the top digit is smaller, exchange 1 from the column to the left.",
                f"Check your answer at the end by adding {b:,} back on to see if you reach {a:,}.",
            ]
            explanation = f"{a:,} − {b:,} = {ans:,} (check: {ans:,} + {b:,} = {a:,})."
        else:
            f1 = rng.randint(3, 12)
            f2 = rng.randint(3, 12)
            n = f1 * f2
            ans = f2
            stem = f"Which factor pairs with {f1} to make {n}?  ({f1} × ? = {n})"
            hints = [
                f"A factor pair multiplies together to make {n}.",
                "Use division as the inverse of multiplication.",
                f"Work out {n} ÷ {f1}.",
            ]
            explanation = f"{f1} × {f2} = {n}, so the missing factor in the pair is {f2}."
    elif difficulty == 2:
        variant = rng.choice(["mul_3x1", "inverse_check", "missing_digit"])
        if variant == "mul_3x1":
            n = rng.randint(114, 489)
            m = rng.randint(3, 8)
            ans = n * m
            stem = f"Work out using short multiplication:  {n} × {m} ="
            hints = [
                f"Partition {n} into {n - (n % 100)}, {(n % 100) - (n % 10)}, and {n % 10} (or use short multiplication).",
                "Multiply the ones first, then tens, then hundreds, carrying any extra tens across.",
                f"Start with the ones: {n % 10} × {m} = {(n % 10) * m}.",
            ]
            explanation = f"{n} × {m} = {ans:,}."
        elif variant == "inverse_check":
            a = rng.randint(1450, 4890)
            b = rng.randint(1120, 3950)
            total = a + b
            ans = b
            stem = f"Use the inverse operation (no need to recalculate from scratch!): If {a:,} + {b:,} = {total:,}, what is {total:,} − {a:,}?"
            hints = [
                "Addition and subtraction are inverse (opposite) operations.",
                "If A + B = C, then C − A must equal B!",
                f"Look at the two numbers that were added to make {total:,}.",
            ]
            explanation = f"Since {a:,} + {b:,} = {total:,}, subtracting {a:,} leaves {b:,}."
        else:
            # Missing tens digit in a clean no-carry 3-digit sum
            h1, h2 = rng.randint(1, 4), rng.randint(1, 4)
            t1 = rng.randint(1, 5)
            t2 = rng.randint(1, 9 - t1)
            o1 = rng.randint(1, 4)
            o2 = rng.randint(1, 9 - o1)
            n1_str = f"{h1}□{o1}"
            n2 = h2 * 100 + t2 * 10 + o2
            total = (h1 + h2) * 100 + (t1 + t2) * 10 + (o1 + o2)
            ans = t1
            stem = f"Find the single missing tens digit (□) in this addition:  {n1_str} + {n2} = {total}"
            hints = [
                f"First check the ones column ({o1} + {o2} = {o1 + o2})—there is no carry into the tens!",
                "Now look only at the tens column.",
                f"What digit □ plus {t2} makes {t1 + t2}?",
            ]
            explanation = f"In the tens column, {t1} + {t2} = {t1 + t2}, so □ = {t1} ({h1}{t1}{o1} + {n2} = {total})."
    else:
        variant = rng.choice(["correspondence", "two_step_hall"])
        if variant == "correspondence":
            item_pairs = [
                ("hats", "scarves", "hat-and-scarf outfits"),
                ("starters", "main courses", "two-course meals"),
                ("tops", "pairs of trousers", "outfits"),
                ("flavours of ice cream", "toppings", "ice-cream combinations"),
            ]
            w1, w2, combo = rng.choice(item_pairs)
            a = rng.randint(3, 8)
            b = rng.randint(3, 7)
            ans = a * b
            stem = (
                f"{name} can choose from {a} different {w1} and {b} different {w2}. "
                f"How many different {combo} are possible altogether?"
            )
            hints = [
                f"For each of the {a} {w1}, there are {b} choices of {w2}.",
                "In combination (correspondence) problems, multiply the number of choices together.",
                f"Work out {a} × {b}.",
            ]
            explanation = f"Each of the {a} choices pairs with {b} options: {a} × {b} = {ans} {combo}."
        else:
            rows = rng.randint(6, 12)
            per_row = rng.randint(8, 15)
            extra = rng.randint(12, 35)
            if rng.random() < 0.5:
                ans = rows * per_row + extra
                stem = (
                    f"For the Year 4 concert, {name} sets out {rows} rows of {per_row} chairs, "
                    f"and then adds {extra} extra chairs at the back. How many chairs are there in total?"
                )
                hints = [
                    "This is a two-step problem—find the chairs in the rows first.",
                    f"Step 1: multiply {rows} × {per_row}.",
                    f"Step 2: add {extra} to {rows * per_row}.",
                ]
                explanation = f"{rows} × {per_row} = {rows * per_row} chairs; {rows * per_row} + {extra} = {ans} chairs."
            else:
                ans = rows * per_row - extra
                stem = (
                    f"A school hall has {rows} rows of {per_row} chairs. "
                    f"If {extra} chairs are moved to another room, how many chairs are left in the hall?"
                )
                hints = [
                    "First find how many chairs were in the hall to start with.",
                    f"Step 1: work out {rows} × {per_row}.",
                    f"Step 2: subtract {extra} from {rows * per_row}.",
                ]
                explanation = f"{rows} × {per_row} = {rows * per_row}; {rows * per_row} − {extra} = {ans} chairs left."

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


# ---------------------------------------------------------------------------
# 2. maths.fractions_decimals
# ---------------------------------------------------------------------------

def _fraction_wall_svg(num1: int, den1: int, den2: int) -> SvgBlock:
    """Draw a two-row fraction bar SVG showing num1/den1 aligned above empty den2-ths."""
    w = 240.0
    x0 = 20.0
    parts = [
        '<svg viewBox="0 0 280 110" xmlns="http://www.w3.org/2000/svg">',
        '<rect x="2" y="2" width="276" height="106" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>',
    ]
    # Top bar: den1 segments, first num1 shaded
    seg1 = w / den1
    for i in range(den1):
        fill = "#38bdf8" if i < num1 else "#f8fafc"
        parts.append(
            f'<rect x="{x0 + i * seg1:.1f}" y="18" width="{seg1:.1f}" height="30" '
            f'fill="{fill}" stroke="#1e293b" stroke-width="1.8"/>'
        )
    # Bottom bar: den2 segments (unshaded for learner to count aligned sections)
    seg2 = w / den2
    for i in range(den2):
        parts.append(
            f'<rect x="{x0 + i * seg2:.1f}" y="58" width="{seg2:.1f}" height="30" '
            f'fill="#f8fafc" stroke="#1e293b" stroke-width="1.8"/>'
        )
    parts.append(
        f'<text x="140" y="102" text-anchor="middle" font-size="11" fill="#475569">'
        f'Top: {num1}/{den1} shaded · Bottom: divided into {den2} equal parts</text>'
    )
    parts.append("</svg>")
    return SvgBlock(
        view_box="0 0 280 110",
        markup="".join(parts),
        alt_text=f"Fraction wall showing {num1}/{den1} shaded above a bar split into {den2} equal parts",
    )


@register_generator("maths.fractions_decimals")
def gen_fractions_decimals(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.fractions_decimals"
    rule = "Equivalent fractions multiply or divide top and bottom by the same number; dividing by 10 or 100 shifts digits right into tenths and hundredths."
    prompt_blocks: list[Any] = []

    if difficulty == 1:
        if rng.random() < 0.55:
            # Equivalent fractions with SVG fraction wall
            num1, den1, factor = rng.choice([
                (1, 2, 3), (1, 2, 4), (1, 2, 5), (1, 2, 6),
                (1, 3, 2), (1, 3, 3), (2, 3, 2), (2, 3, 3),
                (1, 4, 2), (3, 4, 2), (1, 5, 2), (2, 5, 2), (3, 5, 2),
            ])
            num2, den2 = num1 * factor, den1 * factor
            svg = _fraction_wall_svg(num1, den1, den2)
            stem = f"Use the fraction wall to find the equivalent fraction:  {num1}/{den1} = ?/{den2}"
            prompt_blocks = [TextBlock(content=stem), svg]
            ans_str = f"{num2}/{den2}"
            distractors = [
                (f"{num1 + (den2 - den1)}/{den2}", "equivalent_fraction_error"),
                (f"{num1}/{den2}", "equivalent_fraction_error"),
                (f"{max(1, num2 - 1)}/{den2}", "equivalent_fraction_error"),
                (f"{min(den2 - 1, num2 + 1)}/{den2}", "equivalent_fraction_error"),
                (f"{num2 + 2}/{den2}", "equivalent_fraction_error"),
                (f"{max(1, num2 - 2)}/{den2}", "equivalent_fraction_error"),
                (f"{num2}/{den2 + 2}", "equivalent_fraction_error"),
            ]
            hints = [
                f"Look at how many bottom sections line up directly underneath the shaded {num1}/{den1}.",
                rule,
                f"Since {den1} × {factor} = {den2}, multiply the top number ({num1}) by {factor} too.",
            ]
            explanation = f"Multiplying top and bottom by {factor} gives {num1}×{factor} / {den1}×{factor} = {num2}/{den2}."
        else:
            frac, dec, wrongs = rng.choice([
                ("1/4", "0.25", ["0.4", "0.14", "0.5", "0.75", "0.04"]),
                ("1/2", "0.5", ["0.2", "0.12", "0.25", "0.05", "0.75"]),
                ("3/4", "0.75", ["0.34", "0.43", "0.25", "0.7", "0.5"]),
                ("1/10", "0.1", ["0.01", "1.1", "0.25", "0.11", "0.5"]),
                ("3/10", "0.3", ["0.03", "3.1", "0.33", "0.75", "0.13"]),
                ("7/10", "0.7", ["0.07", "7.1", "0.17", "0.75", "0.3"]),
                ("9/10", "0.9", ["0.09", "9.1", "0.19", "0.75", "0.5"]),
            ])
            stem = f"Which decimal is equivalent to the fraction {frac}?"
            prompt_blocks = [TextBlock(content=stem)]
            ans_str = dec
            distractors = [(w, "decimal_place_value_error") for w in wrongs]
            hints = [
                "Think of how many tenths or hundredths make up this fraction.",
                "Remember key Year 4 facts: 1/4 = 0.25, 1/2 = 0.5, 3/4 = 0.75, and 1/10 = 0.1.",
                f"Convert {frac} out of 10 or 100 to read its decimal value.",
            ]
            explanation = f"{frac} is equal to {dec}."
    elif difficulty == 2:
        variant = rng.choice(["same_den_add_sub", "div_10_100"])
        if variant == "same_den_add_sub":
            den = rng.choice([5, 6, 7, 8, 9, 10, 12])
            if rng.random() < 0.5:
                a = rng.randint(1, den - 2)
                b = rng.randint(1, den - a)
                ans_n = a + b
                stem = f"Work out:  {a}/{den} + {b}/{den} ="
                distractors = [
                    (f"{ans_n}/{den * 2}", "equivalent_fraction_error"),
                    (f"{abs(a - b)}/{den}", "wrong_operation_add_sub"),
                    (f"{max(1, ans_n - 1)}/{den}", "equivalent_fraction_error"),
                    (f"{ans_n + 1}/{den}", "equivalent_fraction_error"),
                    (f"{ans_n + 2}/{den}", "equivalent_fraction_error"),
                ]
                hints = [
                    "When the denominators are the same, keep the bottom number unchanged!",
                    "Add only the top numbers (numerators).",
                    f"{a} + {b} = {ans_n}, over {den}.",
                ]
                explanation = f"Keeping the denominator {den} the same: {a}/{den} + {b}/{den} = {ans_n}/{den}."
            else:
                a = rng.randint(3, den)
                b = rng.randint(1, a - 1)
                ans_n = a - b
                stem = f"Work out:  {a}/{den} − {b}/{den} ="
                distractors = [
                    (f"{ans_n}/0", "equivalent_fraction_error"),
                    (f"{a + b}/{den}", "wrong_operation_add_sub"),
                    (f"{ans_n + 1}/{den}", "equivalent_fraction_error"),
                    (f"{max(1, ans_n - 1)}/{den}", "equivalent_fraction_error"),
                    (f"{ans_n}/{den * 2}", "equivalent_fraction_error"),
                ]
                hints = [
                    "Keep the bottom number (denominator) the same when subtracting matching fractions.",
                    "Subtract only the numerators.",
                    f"{a} − {b} = {ans_n}, over {den}.",
                ]
                explanation = f"{a}/{den} − {b}/{den} = {ans_n}/{den}."
            ans_str = f"{ans_n}/{den}"
            prompt_blocks = [TextBlock(content=stem)]
        else:
            divisor = rng.choice([10, 100])
            num = rng.randint(11, 95)
            while num % 10 == 0:
                num += 3
            if divisor == 10:
                ans_str = f"{num / 10:.1f}"
                distractors = [
                    (f"{num / 100:.2f}", "decimal_place_value_error"),
                    (f"{num * 10}", "decimal_place_value_error"),
                    (f"{(num // 10)}.0{num % 10}", "decimal_place_value_error"),
                    (f"{num / 10 + 1:.1f}", "decimal_place_value_error"),
                    (f"{max(0.1, num / 10 - 1):.1f}", "decimal_place_value_error"),
                ]
            else:
                ans_str = f"{num / 100:.2f}"
                distractors = [
                    (f"{num / 10:.1f}", "decimal_place_value_error"),
                    (f"0.0{num}", "decimal_place_value_error"),
                    (f"{num * 100}", "decimal_place_value_error"),
                    (f"{(num + 10) / 100:.2f}", "decimal_place_value_error"),
                    (f"{max(0.01, (num - 10) / 100):.2f}", "decimal_place_value_error"),
                ]
            stem = f"What is {num} ÷ {divisor} written as a decimal?"
            prompt_blocks = [TextBlock(content=stem)]
            hints = [
                f"Dividing by {divisor} shifts every digit {'1 place' if divisor == 10 else '2 places'} to the right.",
                rule,
                f"Check whether the first digit ends up in the {'ones' if divisor == 10 else 'tenths'} column.",
            ]
            explanation = f"Shifting {num} {'1 place' if divisor == 10 else '2 places'} right gives {ans_str}."
    else:
        variant = rng.choice(["compare_2dp", "round_1dp"])
        if variant == "compare_2dp":
            base = rng.randint(1, 6)
            # Classic Year 4 decimal trap: e.g. 3.4 vs 3.39 vs 3.09 vs 3.31 vs 3.19
            t = rng.randint(3, 8)
            largest = f"{base}.{t}2"
            cands = [
                f"{base}.{t - 1}9",
                f"{base}.0{t + 1 if t < 9 else 9}",
                f"{base}.{t}0",
                f"{base}.{t - 2}8",
                f"{base}.{t}1",
            ]
            stem = "Which of these decimals is the LARGEST?"
            prompt_blocks = [TextBlock(content=stem)]
            ans_str = largest
            distractors = [(c, "decimal_place_value_error") for c in cands]
            hints = [
                "Compare the whole numbers first, then the tenths digit, then the hundredths digit.",
                "Add a trailing zero (like 3.40) so every decimal has two decimal places.",
                f"Look for the largest tenths digit first—then break any tie using the hundredths digit.",
            ]
            explanation = f"Comparing tenths then hundredths, {largest} is the largest decimal."
        else:
            whole = rng.randint(2, 24)
            tenth = rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 9])
            ans_int = whole + 1 if tenth >= 5 else whole
            wrong_dir = whole if ans_int == whole + 1 else whole + 1
            stem = f"Round {whole}.{tenth} to the nearest whole number."
            prompt_blocks = [TextBlock(content=stem)]
            ans_str = str(ans_int)
            distractors = [
                (str(wrong_dir), "rounded_wrong_direction"),
                (str(ans_int + 1), "rounded_wrong_direction"),
                (str(max(0, ans_int - 1)), "rounded_wrong_direction"),
                (f"{whole}.0", "decimal_place_value_error"),
                (str(ans_int + 2), "rounded_wrong_direction"),
            ]
            hints = [
                f"Look at the tenths digit ({tenth}).",
                "5 or more rounds up to the next whole number; 4 or less rounds down.",
                f"Is {tenth} at least 5? That decides between {whole} and {whole + 1}.",
            ]
            explanation = f"The tenths digit of {whole}.{tenth} is {tenth}, so it rounds {'up' if tenth >= 5 else 'down'} to {ans_int}."

    options, ans_id = build_text_mcq(rng, ans_str, distractors, count=5)
    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="maths",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=prompt_blocks,
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
    )
    validate_question(q)
    return q


# ---------------------------------------------------------------------------
# 3. maths.measures_conversion
# ---------------------------------------------------------------------------

def _measuring_jug_svg(max_ml: int, major_step: int, minor_divs: int, level_ml: int) -> SvgBlock:
    """Clean vertical measuring cylinder SVG with major labels & minor ticks."""
    y_bot, y_top = 148.0, 22.0
    span = y_bot - y_top
    fill_h = (level_ml / max_ml) * span
    fill_y = y_bot - fill_h

    elems = [
        '<svg viewBox="0 0 180 170" xmlns="http://www.w3.org/2000/svg">',
        '<rect x="2" y="2" width="176" height="166" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>',
        # Liquid fill
        f'<rect x="46" y="{fill_y:.1f}" width="66" height="{fill_h:.1f}" fill="#bae6fd"/>',
        # Cylinder outline
        '<rect x="46" y="18" width="66" height="130" fill="none" stroke="#1e293b" stroke-width="2.4"/>',
    ]
    total_minor = (max_ml // major_step) * minor_divs
    step_ml = max_ml / total_minor
    for i in range(total_minor + 1):
        val = i * step_ml
        y = y_bot - (val / max_ml) * span
        is_major = i % minor_divs == 0
        x2 = 64 if is_major else 56
        sw = "2" if is_major else "1.2"
        elems.append(f'<line x1="46" y1="{y:.1f}" x2="{x2}" y2="{y:.1f}" stroke="#1e293b" stroke-width="{sw}"/>')
        if is_major:
            elems.append(
                f'<text x="122" y="{y + 4:.1f}" font-size="11" font-weight="600" fill="#1e293b">{int(val)} ml</text>'
            )
    # Surface meniscus highlight
    elems.append(f'<line x1="46" y1="{fill_y:.1f}" x2="112" y2="{fill_y:.1f}" stroke="#0284c7" stroke-width="2.4"/>')
    elems.append("</svg>")
    return SvgBlock(
        view_box="0 0 180 170",
        markup="".join(elems),
        alt_text=f"Measuring jug marked up to {max_ml} ml filled to {level_ml} ml",
    )


@register_generator("maths.measures_conversion")
def gen_measures_conversion(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.measures_conversion"
    rule = "Convert both quantities to the same unit first—1 km = 1,000 m, 1 m = 100 cm, 1 cm = 10 mm, 1 kg = 1,000 g, 1 l = 1,000 ml, and 1 h = 60 min."
    name = rng.choice(_NAMES)
    prompt_blocks: list[Any] = []

    if difficulty == 1:
        kind = rng.choice(["km_m", "m_cm", "cm_mm", "kg_g", "l_ml"])
        if kind == "km_m":
            n = rng.randint(2, 9)
            ans, unit = n * 1000, "m"
            stem = f"Convert {n} km into metres (m)."
            hints = ["'Kilo' means one thousand.", "1 km = 1,000 m.", f"Multiply {n} by 1,000."]
            explanation = f"{n} km × 1,000 = {ans:,} m."
        elif kind == "m_cm":
            n = rng.randint(2, 12)
            ans, unit = n * 100, "cm"
            stem = f"Convert {n} m into centimetres (cm)."
            hints = ["'Centi' means one hundredth (100 cm in 1 m).", "1 m = 100 cm.", f"Multiply {n} by 100."]
            explanation = f"{n} m × 100 = {ans:,} cm."
        elif kind == "cm_mm":
            n = rng.randint(3, 25)
            ans, unit = n * 10, "mm"
            stem = f"Convert {n} cm into millimetres (mm)."
            hints = ["Check a classroom ruler—there are 10 tiny mm marks inside every 1 cm.", "1 cm = 10 mm.", f"Multiply {n} by 10."]
            explanation = f"{n} cm × 10 = {ans} mm."
        elif kind == "kg_g":
            n = rng.randint(2, 8)
            ans, unit = n * 1000, "g"
            stem = f"Convert {n} kg into grams (g)."
            hints = ["'Kilo' means one thousand.", "1 kg = 1,000 g.", f"Multiply {n} by 1,000."]
            explanation = f"{n} kg × 1,000 = {ans:,} g."
        else:
            n = rng.randint(2, 7)
            ans, unit = n * 1000, "ml"
            stem = f"Convert {n} litres into millilitres (ml)."
            hints = ["'Milli' means one thousandth (1,000 ml in 1 litre).", "1 litre = 1,000 ml.", f"Multiply {n} by 1,000."]
            explanation = f"{n} l × 1,000 = {ans:,} ml."
        prompt_blocks = [TextBlock(content=stem)]
    elif difficulty == 2:
        variant = rng.choice(["scale_svg", "time_units"])
        if variant == "scale_svg":
            max_ml, major_step, minor_divs = rng.choice([
                (500, 100, 2),  # 50 ml ticks
                (400, 100, 4),  # 25 ml ticks
                (500, 100, 5),  # 20 ml ticks
            ])
            tick_val = major_step // minor_divs
            tick_idx = rng.randint(2, (max_ml // tick_val) - 1)
            while tick_idx % minor_divs == 0:
                tick_idx += 1
            ans = tick_idx * tick_val
            unit = "ml"
            svg = _measuring_jug_svg(max_ml, major_step, minor_divs, ans)
            stem = "Read the measuring scale carefully. How many millilitres (ml) of water are in the jug?"
            prompt_blocks = [TextBlock(content=stem), svg]
            hints = [
                f"Count how many equal gaps sit between 0 ml and {major_step} ml ({minor_divs} gaps).",
                f"Each small mark is worth {major_step} ÷ {minor_divs} = {tick_val} ml.",
                f"Count up in {tick_val} ml steps from the labelled mark just below the water line.",
            ]
            explanation = f"Each small mark is {tick_val} ml, so the water level sits at {ans} ml."
        else:
            sub = rng.choice(["h_to_m", "m_to_s", "w_to_d"])
            if sub == "h_to_m":
                h = rng.randint(2, 5)
                extra = rng.choice([10, 15, 20, 25, 30, 45])
                ans, unit = h * 60 + extra, "minutes"
                stem = f"Convert {h} hours and {extra} minutes into minutes."
                hints = ["There are 60 minutes in 1 hour.", f"{h} hours = {h} × 60 = {h * 60} minutes.", f"Add {extra} minutes to {h * 60}."]
                explanation = f"{h} × 60 = {h * 60} minutes; {h * 60} + {extra} = {ans} minutes."
            elif sub == "m_to_s":
                m = rng.randint(2, 6)
                extra = rng.choice([10, 15, 20, 30, 45])
                ans, unit = m * 60 + extra, "seconds"
                stem = f"Convert {m} minutes and {extra} seconds into seconds."
                hints = ["There are 60 seconds in 1 minute.", f"{m} minutes = {m} × 60 = {m * 60} seconds.", f"Add {extra} seconds to {m * 60}."]
                explanation = f"{m} × 60 = {m * 60} seconds; {m * 60} + {extra} = {ans} seconds."
            else:
                w = rng.randint(3, 9)
                extra = rng.randint(1, 6)
                ans, unit = w * 7 + extra, "days"
                stem = f"How many days are there in {w} weeks and {extra} days?"
                hints = ["There are 7 days in 1 week.", f"{w} weeks = {w} × 7 = {w * 7} days.", f"Add {extra} days to {w * 7}."]
                explanation = f"{w} × 7 = {w * 7} days; {w * 7} + {extra} = {ans} days."
            prompt_blocks = [TextBlock(content=stem)]
    else:
        sub = rng.choice(["ribbon_m_cm", "jug_l_ml", "parcel_kg_g"])
        if sub == "ribbon_m_cm":
            metres = rng.randint(2, 5)
            cut_cm = rng.randint(35, 165)
            ans, unit = metres * 100 - cut_cm, "cm"
            stem = f"{name} has a {metres} m length of ribbon and cuts off {cut_cm} cm. How many centimetres (cm) of ribbon are left?"
            hints = [
                f"Convert {metres} m into centimetres first.",
                f"{metres} m = {metres * 100} cm.",
                f"Now work out {metres * 100} − {cut_cm}.",
            ]
            explanation = f"{metres} m = {metres * 100} cm. {metres * 100} − {cut_cm} = {ans} cm."
        elif sub == "jug_l_ml":
            litres = rng.choice([1, 2])
            glasses = rng.choice([2, 3, 4])
            glass_ml = rng.choice([150, 200, 225, 250])
            used = glasses * glass_ml
            if used >= litres * 1000:
                litres = 2
            ans, unit = litres * 1000 - used, "ml"
            stem = (
                f"A pitcher holds {litres} litre{'s' if litres > 1 else ''} of lemonade. "
                f"{name} pours {glasses} glasses of {glass_ml} ml each. How many millilitres (ml) remain?"
            )
            hints = [
                f"Convert {litres} litre{'s' if litres > 1 else ''} to {litres * 1000:,} ml.",
                f"Find the total poured: {glasses} × {glass_ml} = {used} ml.",
                f"Subtract {used} ml from {litres * 1000:,} ml.",
            ]
            explanation = f"{litres} l = {litres * 1000} ml. Poured = {glasses} × {glass_ml} = {used} ml. Left = {ans} ml."
        else:
            kg = rng.randint(2, 4)
            remove_g = rng.choice([350, 450, 625, 750, 850])
            ans, unit = kg * 1000 - remove_g, "g"
            stem = f"A crate of apples weighs {kg} kg. {name} takes out {remove_g} g of apples. How many grams (g) remain?"
            hints = [
                f"Convert {kg} kg into grams first (1 kg = 1,000 g).",
                f"{kg} kg = {kg * 1000:,} g.",
                f"Subtract {remove_g} g from {kg * 1000:,} g.",
            ]
            explanation = f"{kg} kg = {kg * 1000} g; {kg * 1000} − {remove_g} = {ans} g."
        prompt_blocks = [TextBlock(content=stem)]

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="maths",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="numeric",
        prompt=prompt_blocks,
        answer=str(ans),
        unit_label=unit,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
    )
    validate_question(q)
    return q


# ---------------------------------------------------------------------------
# 4. maths.shape_angles_symmetry
# ---------------------------------------------------------------------------

def _angle_svg(deg: int) -> SvgBlock:
    """Render an angle of `deg` degrees with two rays and an arc."""
    ox, oy = 48.0, 108.0
    length = 76.0
    x1, y1 = ox + length, oy
    rad = math.radians(deg)
    x2 = ox + length * math.cos(rad)
    y2 = oy - length * math.sin(rad)

    arc_r = 26.0
    ax1, ay1 = ox + arc_r, oy
    ax2 = ox + arc_r * math.cos(rad)
    ay2 = oy - arc_r * math.sin(rad)

    if deg == 90:
        arc = f'<polyline points="{ox + 16:.1f},{oy:.1f} {ox + 16:.1f},{oy - 16:.1f} {ox:.1f},{oy - 16:.1f}" fill="none" stroke="#0284c7" stroke-width="2.2"/>'
    else:
        arc = f'<path d="M {ax1:.1f} {ay1:.1f} A {arc_r:.1f} {arc_r:.1f} 0 0 0 {ax2:.1f} {ay2:.1f}" fill="none" stroke="#0284c7" stroke-width="2.4"/>'

    markup = (
        '<svg viewBox="0 0 180 135" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="2" y="2" width="176" height="131" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>'
        f'<line x1="{ox:.1f}" y1="{oy:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="#1e293b" stroke-width="3" stroke-linecap="round"/>'
        f'<line x1="{ox:.1f}" y1="{oy:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#1e293b" stroke-width="3" stroke-linecap="round"/>'
        f'{arc}'
        f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="3.5" fill="#1e293b"/>'
        "</svg>"
    )
    return SvgBlock(view_box="0 0 180 135", markup=markup, alt_text=f"Angle measuring {deg} degrees")


def _geometry_shape_svg(shape_name: str) -> SvgBlock:
    """Clean labelled 2D polygon SVGs for Year 4 classification & symmetry."""
    shapes = {
        "Equilateral triangle": (
            '<polygon points="90,22 146,118 34,118" fill="#e0f2fe" stroke="#1e293b" stroke-width="2.6" stroke-linejoin="round"/>'
            '<line x1="57" y1="67" x2="67" y2="73" stroke="#0284c7" stroke-width="2.2"/>'
            '<line x1="123" y1="67" x2="113" y2="73" stroke="#0284c7" stroke-width="2.2"/>'
            '<line x1="90" y1="112" x2="90" y2="124" stroke="#0284c7" stroke-width="2.2"/>'
        ),
        "Isosceles triangle": (
            '<polygon points="90,18 128,120 52,120" fill="#fef3c7" stroke="#1e293b" stroke-width="2.6" stroke-linejoin="round"/>'
            '<line x1="65" y1="68" x2="77" y2="71" stroke="#0284c7" stroke-width="2.2"/>'
            '<line x1="115" y1="68" x2="103" y2="71" stroke="#0284c7" stroke-width="2.2"/>'
        ),
        "Right-angled triangle": (
            '<polygon points="44,24 44,118 148,118" fill="#dcfce7" stroke="#1e293b" stroke-width="2.6" stroke-linejoin="round"/>'
            '<polyline points="44,102 60,102 60,118" fill="none" stroke="#0284c7" stroke-width="2.2"/>'
        ),
        "Scalene triangle": (
            '<polygon points="36,116 74,24 152,102" fill="#f3e8ff" stroke="#1e293b" stroke-width="2.6" stroke-linejoin="round"/>'
        ),
        "Square": (
            '<rect x="46" y="26" width="88" height="88" fill="#e0f2fe" stroke="#1e293b" stroke-width="2.6"/>'
            '<polyline points="46,98 62,98 62,114" fill="none" stroke="#0284c7" stroke-width="2"/>'
        ),
        "Rectangle": (
            '<rect x="28" y="38" width="124" height="64" fill="#fef3c7" stroke="#1e293b" stroke-width="2.6"/>'
            '<polyline points="28,86 44,86 44,102" fill="none" stroke="#0284c7" stroke-width="2"/>'
        ),
        "Rhombus": (
            '<polygon points="90,18 144,70 90,122 36,70" fill="#dcfce7" stroke="#1e293b" stroke-width="2.6" stroke-linejoin="round"/>'
            '<line x1="60" y1="40" x2="66" y2="48" stroke="#0284c7" stroke-width="2"/>'
            '<line x1="120" y1="40" x2="114" y2="48" stroke="#0284c7" stroke-width="2"/>'
            '<line x1="60" y1="100" x2="66" y2="92" stroke="#0284c7" stroke-width="2"/>'
            '<line x1="120" y1="100" x2="114" y2="92" stroke="#0284c7" stroke-width="2"/>'
        ),
        "Parallelogram": (
            '<polygon points="56,34 152,34 124,106 28,106" fill="#fce7f3" stroke="#1e293b" stroke-width="2.6" stroke-linejoin="round"/>'
        ),
        "Trapezium": (
            '<polygon points="62,34 118,34 148,106 32,106" fill="#f3e8ff" stroke="#1e293b" stroke-width="2.6" stroke-linejoin="round"/>'
        ),
        "Regular pentagon": (
            '<polygon points="90,18 140,54 121,114 59,114 40,54" fill="#e0f2fe" stroke="#1e293b" stroke-width="2.6" stroke-linejoin="round"/>'
        ),
        "Regular hexagon": (
            '<polygon points="90,18 136,44 136,96 90,122 44,96 44,44" fill="#fef3c7" stroke="#1e293b" stroke-width="2.6" stroke-linejoin="round"/>'
        ),
    }
    body = shapes[shape_name]
    markup = (
        '<svg viewBox="0 0 180 140" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="2" y="2" width="176" height="136" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>'
        f'{body}</svg>'
    )
    return SvgBlock(view_box="0 0 180 140", markup=markup, alt_text=f"2D geometric shape: {shape_name}")


@register_generator("maths.shape_angles_symmetry")
def gen_shape_angles_symmetry(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.shape_angles_symmetry"
    rule = "Acute angles are smaller than a right angle (90°) and obtuse angles are between 90° and 180°; a line of symmetry folds a shape into two matching halves."
    prompt_blocks: list[Any] = []

    if difficulty == 1:
        if rng.random() < 0.5:
            tri_bank = [
                ("Equilateral triangle", "All 3 sides are equal (shown by 3 matching tick marks)."),
                ("Isosceles triangle", "Exactly 2 sides are equal (shown by 2 matching tick marks)."),
                ("Right-angled triangle", "One corner has a square 90° right-angle symbol."),
                ("Scalene triangle", "All 3 sides have different lengths and there is no right angle."),
            ]
            ans_str, why = rng.choice(tri_bank)
            svg = _geometry_shape_svg(ans_str)
            stem = "What type of triangle is shown below?"
            distractors = [
                (name, "shape_property_confusion")
                for name, _ in tri_bank
                if name != ans_str
            ] + [("Square", "shape_property_confusion")]
            hints = [
                "Check the tick marks on the sides and look for a square right-angle corner.",
                "Equilateral = 3 equal sides; Isosceles = 2 equal sides; Scalene = 0 equal sides.",
                why,
            ]
            explanation = f"This is a {ans_str.lower()}: {why}"
        else:
            quad_bank = [
                ("Square", "4 equal sides and 4 right angles."),
                ("Rectangle", "Opposite sides are equal (two longer, two shorter) and all 4 corners are right angles."),
                ("Rhombus", "All 4 sides are equal in length, like a tilted square, without right angles."),
                ("Parallelogram", "Two pairs of parallel slanting opposite sides, without right angles."),
                ("Trapezium", "Exactly one pair of parallel sides (top and bottom)."),
            ]
            ans_str, why = rng.choice(quad_bank)
            svg = _geometry_shape_svg(ans_str)
            stem = "Which quadrilateral is shown below?"
            distractors = [(name, "shape_property_confusion") for name, _ in quad_bank if name != ans_str]
            hints = [
                "Count parallel sides, equal sides, and check whether the corners are right angles.",
                "A rhombus has 4 equal sides; a trapezium has just 1 pair of parallel sides.",
                why,
            ]
            explanation = f"This quadrilateral is a {ans_str.lower()}: {why}"
        prompt_blocks = [TextBlock(content=stem), svg]
    elif difficulty == 2:
        deg = rng.choice([28, 40, 55, 72, 90, 112, 128, 145, 160])
        if deg < 90:
            ans_str = "Acute angle"
            why = f"it is smaller than a right angle (90°)"
        elif deg == 90:
            ans_str = "Right angle"
            why = "it forms an exact 90° square corner"
        else:
            ans_str = "Obtuse angle"
            why = "it is larger than a right angle (90°) and smaller than a straight line (180°)"
        svg = _angle_svg(deg)
        stem = "Classify the angle shown in the diagram below."
        prompt_blocks = [TextBlock(content=stem), svg]
        distractors = [
            (lbl, "angle_type_confusion")
            for lbl in ["Acute angle", "Right angle", "Obtuse angle", "Straight angle (180°)", "Full turn (360°)"]
            if lbl != ans_str
        ]
        hints = [
            "Compare the opening to the square corner of a page (a 90° right angle).",
            rule,
            f"Ask: is this opening tighter than 90°, exactly 90°, or wider than 90°?",
        ]
        explanation = f"This is an {ans_str.lower()} because {why}."
    else:
        sym_bank = [
            ("Square", 4, "A square folds symmetrically vertically, horizontally, and across both diagonals (4 lines)."),
            ("Rectangle", 2, "A non-square rectangle has 2 lines of symmetry (vertical and horizontal—diagonals do not match!)."),
            ("Equilateral triangle", 3, "An equilateral triangle has 3 lines of symmetry, one from each vertex."),
            ("Isosceles triangle", 1, "An isosceles triangle has 1 vertical line of symmetry down the middle."),
            ("Regular pentagon", 5, "A regular pentagon has 5 equal sides and 5 lines of symmetry."),
            ("Regular hexagon", 6, "A regular hexagon has 6 equal sides and 6 lines of symmetry."),
            ("Parallelogram", 0, "A slanted parallelogram has 0 lines of symmetry—folding it never matches both halves!"),
            ("Scalene triangle", 0, "A scalene triangle has 3 different sides and 0 lines of symmetry."),
        ]
        shape_name, lines_count, why = rng.choice(sym_bank)
        svg = _geometry_shape_svg(shape_name)
        stem = f"How many lines of symmetry does this {shape_name.lower()} have?"
        prompt_blocks = [TextBlock(content=stem), svg]
        ans_str = str(lines_count)
        distractors = [
            (str(c), "symmetry_line_miscount")
            for c in [0, 1, 2, 3, 4, 5, 6]
            if c != lines_count
        ]
        hints = [
            "Imagine folding the shape along a straight line so both halves land directly on top of each other.",
            rule,
            "Check vertical, horizontal, and diagonal folds carefully (remember a rectangle's diagonal does NOT fold symmetrically!).",
        ]
        explanation = why

    options, ans_id = build_text_mcq(rng, ans_str, distractors, count=5)
    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="maths",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=prompt_blocks,
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
    )
    validate_question(q)
    return q


# ---------------------------------------------------------------------------
# 5. maths.coordinates_translation
# ---------------------------------------------------------------------------

def _coordinate_grid_svg(points: list[tuple[int, int, str]]) -> SvgBlock:
    """First-quadrant 0..6 × 0..6 SVG coordinate grid with labelled points."""
    origin_x, origin_y = 32, 166
    step = 24
    elems = [
        '<svg viewBox="0 0 205 200" xmlns="http://www.w3.org/2000/svg">',
        '<rect x="2" y="2" width="201" height="196" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>',
    ]
    # Grid lines
    for i in range(7):
        x = origin_x + i * step
        y = origin_y - i * step
        sw = "2" if i == 0 else "1"
        col = "#1e293b" if i == 0 else "#cbd5e1"
        elems.append(f'<line x1="{x}" y1="{origin_y}" x2="{x}" y2="{origin_y - 6 * step}" stroke="{col}" stroke-width="{sw}"/>')
        elems.append(f'<line x1="{origin_x}" y1="{y}" x2="{origin_x + 6 * step}" y2="{y}" stroke="{col}" stroke-width="{sw}"/>')
        elems.append(f'<text x="{x}" y="{origin_y + 15}" text-anchor="middle" font-size="11" font-weight="600" fill="#334155">{i}</text>')
        if i > 0:
            elems.append(f'<text x="{origin_x - 12}" y="{y + 4}" text-anchor="middle" font-size="11" font-weight="600" fill="#334155">{i}</text>')

    elems.append(f'<text x="{origin_x + 6 * step + 14}" y="{origin_y + 4}" font-size="12" font-weight="700" fill="#0284c7">x</text>')
    elems.append(f'<text x="{origin_x}" y="{origin_y - 6 * step - 8}" text-anchor="middle" font-size="12" font-weight="700" fill="#0284c7">y</text>')

    for px, py, label in points:
        cx = origin_x + px * step
        cy = origin_y - py * step
        elems.append(f'<circle cx="{cx}" cy="{cy}" r="5.5" fill="#f59e0b" stroke="#1e293b" stroke-width="1.8"/>')
        elems.append(f'<text x="{cx + 8}" y="{cy - 6}" font-size="12" font-weight="700" fill="#1e293b">{label}</text>')

    elems.append("</svg>")
    pt_desc = ", ".join(f"{lbl} at ({x}, {y})" for x, y, lbl in points)
    return SvgBlock(view_box="0 0 205 200", markup="".join(elems), alt_text=f"First-quadrant grid showing {pt_desc}")


@register_generator("maths.coordinates_translation")
def gen_coordinates_translation(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.coordinates_translation"
    rule = "Always read the x-coordinate first (along the corridor) and the y-coordinate second (up the stairs) as (x, y)."

    if difficulty == 1:
        x = rng.randint(1, 6)
        y = rng.choice([v for v in range(1, 7) if v != x])
        svg = _coordinate_grid_svg([(x, y, "P")])
        stem = "What are the coordinates of point P on this grid?"
        ans_str = f"({x}, {y})"
        distractors = [
            (f"({y}, {x})", "swapped_xy_coordinates"),
            (f"({max(0, x - 1)}, {y})", "scale_interval_misread"),
            (f"({x}, {max(0, y - 1)})", "scale_interval_misread"),
            (f"({min(6, x + 1)}, {y})", "scale_interval_misread"),
            (f"({x}, {min(6, y + 1)})", "scale_interval_misread"),
            (f"({min(6, y + 1)}, {x})", "swapped_xy_coordinates"),
        ]
        hints = [
            "Start at (0, 0) and go across along the x-axis first until you are directly under P.",
            rule,
            f"Point P is at x = {x}. Now count straight up to read y.",
        ]
        explanation = f"Go {x} along the x-axis and {y} up the y-axis, giving ({x}, {y})."
    elif difficulty == 2:
        dx = rng.choice([-3, -2, -1, 1, 2, 3])
        dy = rng.choice([-3, -2, -1, 1, 2, 3])
        x = rng.randint(max(0, -dx), min(6, 6 - dx))
        y = rng.randint(max(0, -dy), min(6, 6 - dy))
        nx, ny = x + dx, y + dy
        while nx == ny:
            if nx < 6:
                x = max(0, x - 1) if dx > 0 else x
                nx = x + dx
                break
            y = max(0, y - 1) if dy > 0 else y
            ny = y + dy
            break
        svg = _coordinate_grid_svg([(x, y, "A")])
        h_dir = f"{abs(dx)} squares {'right' if dx > 0 else 'left'}"
        v_dir = f"{abs(dy)} squares {'up' if dy > 0 else 'down'}"
        stem = f"Point A is translated {h_dir} and {v_dir}. What are its new coordinates?"
        ans_str = f"({nx}, {ny})"
        distractors = [
            (f"({ny}, {nx})", "swapped_xy_coordinates"),
            (f"({max(0, min(6, x - dx))}, {ny})", "wrong_translation_direction"),
            (f"({nx}, {max(0, min(6, y - dy))})", "wrong_translation_direction"),
            (f"({x}, {y})", "wrong_translation_direction"),
            (f"({max(0, nx - 1)}, {ny})", "wrong_translation_direction"),
            (f"({min(6, nx + 1)}, {ny})", "wrong_translation_direction"),
            (f"({nx}, {max(0, ny - 1)})", "wrong_translation_direction"),
        ]
        hints = [
            f"First read A's starting position: ({x}, {y}).",
            "Moving right adds to x (left subtracts); moving up adds to y (down subtracts).",
            f"New x = {x} {'+' if dx > 0 else '−'} {abs(dx)} = {nx}. Now find the new y!",
        ]
        explanation = f"Starting at ({x}, {y}), moving {h_dir} gives x = {nx} and moving {v_dir} gives y = {ny}: ({nx}, {ny})."
    else:
        # Three vertices of a rectangle plotted; find the missing 4th vertex
        x1 = rng.randint(1, 3)
        w = rng.randint(2, 3)
        x2 = x1 + w
        y1 = rng.randint(1, 3)
        h = rng.randint(2, 3)
        y2 = y1 + h
        corners = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
        missing_idx = rng.randint(0, 3)
        mx, my = corners[missing_idx]
        shown = [(cx, cy, lbl) for (cx, cy), lbl in zip([c for i, c in enumerate(corners) if i != missing_idx], ["A", "B", "C"])]
        svg = _coordinate_grid_svg(shown)
        stem = "Points A, B, and C are three corners of a rectangle. What are the coordinates of the missing fourth corner D?"
        ans_str = f"({mx}, {my})"
        distractors = [
            (f"({my}, {mx})", "swapped_xy_coordinates"),
            (f"({max(0, mx - 1)}, {my})", "scale_interval_misread"),
            (f"({mx}, {max(0, my - 1)})", "scale_interval_misread"),
            (f"({min(6, mx + 1)}, {my})", "scale_interval_misread"),
            (f"({mx}, {min(6, my + 1)})", "scale_interval_misread"),
            (f"({max(0, mx - 1)}, {max(0, my - 1)})", "scale_interval_misread"),
            (f"({max(0, mx - 2)}, {my})", "scale_interval_misread"),
            (f"({mx}, {max(0, my - 2)})", "scale_interval_misread"),
            (f"({x1 if mx == x2 else x2}, {y1 if my == y2 else y2})", "wrong_translation_direction"),
        ]
        hints = [
            "Opposite sides of a rectangle are equal and line up vertically and horizontally.",
            rule,
            f"The missing corner shares x = {mx} with one corner and y = {my} with another.",
        ]
        explanation = f"Aligning horizontally and vertically with the other corners puts D at ({mx}, {my})."

    options, ans_id = build_text_mcq(rng, ans_str, distractors, count=5)
    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="maths",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=stem), svg],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
    )
    validate_question(q)
    return q


# ---------------------------------------------------------------------------
# 6. maths.data_handling
# ---------------------------------------------------------------------------

def _bar_chart_svg(title: str, labels: list[str], values: list[int], y_max: int, y_step: int) -> SvgBlock:
    x0, y_bot, y_top = 42.0, 146.0, 32.0
    chart_h = y_bot - y_top
    bar_w = 32.0
    gap = 18.0
    colors = ["#38bdf8", "#34d399", "#fbbf24", "#a78bfa"]

    elems = [
        '<svg viewBox="0 0 265 182" xmlns="http://www.w3.org/2000/svg">',
        '<rect x="2" y="2" width="261" height="178" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>',
        f'<text x="132" y="20" text-anchor="middle" font-size="12" font-weight="700" fill="#1e293b">{title}</text>',
    ]
    for val in range(0, y_max + 1, y_step):
        y = y_bot - (val / y_max) * chart_h
        elems.append(f'<line x1="{x0:.1f}" y1="{y:.1f}" x2="248" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        elems.append(f'<text x="{x0 - 6:.1f}" y="{y + 4:.1f}" text-anchor="end" font-size="10" font-weight="600" fill="#475569">{val}</text>')

    elems.append(f'<line x1="{x0:.1f}" y1="{y_top:.1f}" x2="{x0:.1f}" y2="{y_bot:.1f}" stroke="#1e293b" stroke-width="2"/>')
    elems.append(f'<line x1="{x0:.1f}" y1="{y_bot:.1f}" x2="248" y2="{y_bot:.1f}" stroke="#1e293b" stroke-width="2"/>')

    for i, (lbl, val) in enumerate(zip(labels, values)):
        bx = x0 + 14 + i * (bar_w + gap)
        bh = (val / y_max) * chart_h
        by = y_bot - bh
        elems.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" '
            f'fill="{colors[i % len(colors)]}" stroke="#1e293b" stroke-width="1.6"/>'
        )
        elems.append(
            f'<text x="{bx + bar_w / 2:.1f}" y="{y_bot + 16:.1f}" text-anchor="middle" font-size="10" font-weight="600" fill="#1e293b">{lbl}</text>'
        )

    elems.append("</svg>")
    summary = ", ".join(f"{l}={v}" for l, v in zip(labels, values))
    return SvgBlock(view_box="0 0 265 182", markup="".join(elems), alt_text=f"Bar chart {title}: {summary}")


def _time_graph_svg(title: str, times: list[str], temps: list[int], y_max: int, y_step: int) -> SvgBlock:
    x0, y_bot, y_top = 42.0, 144.0, 32.0
    chart_h = y_bot - y_top
    x_step = 46.0

    elems = [
        '<svg viewBox="0 0 270 180" xmlns="http://www.w3.org/2000/svg">',
        '<rect x="2" y="2" width="266" height="176" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>',
        f'<text x="135" y="20" text-anchor="middle" font-size="12" font-weight="700" fill="#1e293b">{title}</text>',
    ]
    for val in range(0, y_max + 1, y_step):
        y = y_bot - (val / y_max) * chart_h
        elems.append(f'<line x1="{x0:.1f}" y1="{y:.1f}" x2="250" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        elems.append(f'<text x="{x0 - 6:.1f}" y="{y + 4:.1f}" text-anchor="end" font-size="10" font-weight="600" fill="#475569">{val}°C</text>')

    elems.append(f'<line x1="{x0:.1f}" y1="{y_top:.1f}" x2="{x0:.1f}" y2="{y_bot:.1f}" stroke="#1e293b" stroke-width="2"/>')
    elems.append(f'<line x1="{x0:.1f}" y1="{y_bot:.1f}" x2="250" y2="{y_bot:.1f}" stroke="#1e293b" stroke-width="2"/>')

    pts = []
    for i, (tm, val) in enumerate(zip(times, temps)):
        px = x0 + 16 + i * x_step
        py = y_bot - (val / y_max) * chart_h
        pts.append((px, py, tm))

    poly = " ".join(f"{px:.1f},{py:.1f}" for px, py, _ in pts)
    elems.append(f'<polyline points="{poly}" fill="none" stroke="#0284c7" stroke-width="2.6"/>')
    for px, py, tm in pts:
        elems.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.2" fill="#f59e0b" stroke="#1e293b" stroke-width="1.5"/>')
        elems.append(f'<text x="{px:.1f}" y="{y_bot + 16:.1f}" text-anchor="middle" font-size="10" font-weight="600" fill="#1e293b">{tm}</text>')

    elems.append("</svg>")
    summary = ", ".join(f"{t}={v}°C" for t, v in zip(times, temps))
    return SvgBlock(view_box="0 0 270 180", markup="".join(elems), alt_text=f"Time graph {title}: {summary}")


@register_generator("maths.data_handling")
def gen_data_handling(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.data_handling"
    rule = "Check the vertical scale or key carefully before reading values, then add or subtract carefully to compare categories."

    themes = [
        ("Year 4 Favourite Sports", ["Swim", "Cycle", "Tennis", "Run"]),
        ("Books Read in October", ["Oak", "Birch", "Willow", "Maple"]),
        ("School Fair Cake Sales", ["Lemon", "Choc", "Berry", "Carrot"]),
    ]
    title, labels = rng.choice(themes)

    if difficulty == 1:
        y_step = rng.choice([2, 5])
        y_max = y_step * 6
        values = [rng.randint(2, 6) * y_step for _ in labels]
        idx = rng.randint(0, 3)
        ans = values[idx]
        svg = _bar_chart_svg(title, labels, values, y_max, y_step)
        stem = f"Look at the bar chart '{title}'. What is the value shown for {labels[idx]}?"
        unit = None
        hints = [
            f"Find the bar labelled '{labels[idx]}' along the bottom axis.",
            f"Trace straight across from the top of the bar to the vertical scale (counting in {y_step}s).",
            f"The top of the {labels[idx]} bar lines up with {ans}.",
        ]
        explanation = f"Tracing across from the top of the '{labels[idx]}' bar gives {ans}."
    elif difficulty == 2:
        y_step = rng.choice([4, 5, 10])
        y_max = y_step * 5
        # Allow half-step readings too (e.g., multiples of y_step // 2 for step=4 or 10)
        sub_step = y_step // 2 if y_step in (4, 10) else y_step
        values = [rng.randint(2, y_max // sub_step) * sub_step for _ in labels]
        i1, i2 = rng.sample(range(4), 2)
        if values[i1] < values[i2]:
            i1, i2 = i2, i1
        if values[i1] == values[i2]:
            values[i1] = min(y_max, values[i1] + sub_step)
        svg = _bar_chart_svg(title, labels, values, y_max, y_step)
        unit = None
        if rng.random() < 0.5:
            ans = values[i1] - values[i2]
            stem = f"Use the bar chart '{title}'. How many more is {labels[i1]} than {labels[i2]}?"
            hints = [
                f"Read the height of both '{labels[i1]}' and '{labels[i2]}' carefully (each line steps by {y_step}).",
                "Subtract the smaller value from the larger value to find the difference.",
                f"{labels[i1]} = {values[i1]} and {labels[i2]} = {values[i2]}. Now subtract.",
            ]
            explanation = f"{labels[i1]} is {values[i1]} and {labels[i2]} is {values[i2]}; {values[i1]} − {values[i2]} = {ans}."
        else:
            ans = values[i1] + values[i2]
            stem = f"Use the bar chart '{title}'. What is the combined total of {labels[i1]} and {labels[i2]}?"
            hints = [
                f"Read '{labels[i1]}' and '{labels[i2]}' from the vertical scale first.",
                "Add the two readings together.",
                f"{labels[i1]} = {values[i1]} and {labels[i2]} = {values[i2]}. Now add them.",
            ]
            explanation = f"{labels[i1]} ({values[i1]}) + {labels[i2]} ({values[i2]}) = {ans}."
    else:
        if rng.random() < 0.55:
            times = ["9am", "10am", "11am", "12pm", "1pm"]
            t0 = rng.randint(6, 12)
            temps = [t0]
            for _ in range(4):
                temps.append(min(24, temps[-1] + rng.choice([2, 3, 4])))
            y_max, y_step = 24, 4
            svg = _time_graph_svg("Playground Temperature", times, temps, y_max, y_step)
            i1, i2 = rng.choice([(0, 3), (0, 4), (1, 4), (1, 3)])
            ans = temps[i2] - temps[i1]
            unit = "°C"
            stem = (
                f"Look at the time graph 'Playground Temperature'. "
                f"By how many degrees (°C) did the temperature rise between {times[i1]} and {times[i2]}?"
            )
            hints = [
                f"Read the dot above {times[i1]} and the dot above {times[i2]} carefully.",
                "Find the rise by subtracting the earlier temperature from the later temperature.",
                f"At {times[i1]} it was {temps[i1]}°C, and at {times[i2]} it was {temps[i2]}°C.",
            ]
            explanation = f"{temps[i2]}°C − {temps[i1]}°C = {ans}°C."
        else:
            y_step = 5
            y_max = 30
            values = [rng.randint(2, 6) * 5 for _ in labels]
            # Ensure A+B > C cleanly
            values[0] = max(values[0], 15)
            values[1] = max(values[1], 15)
            values[2] = min(values[2], 20)
            ans = (values[0] + values[1]) - values[2]
            unit = None
            svg = _bar_chart_svg(title, labels, values, y_max, y_step)
            stem = (
                f"Use the bar chart '{title}'. How much greater is the total of {labels[0]} and {labels[1]} "
                f"combined than {labels[2]}?"
            )
            hints = [
                f"First add {labels[0]} and {labels[1]} together.",
                f"Then subtract {labels[2]} from that total.",
                f"{labels[0]} ({values[0]}) + {labels[1]} ({values[1]}) = {values[0] + values[1]}; subtract {values[2]}.",
            ]
            explanation = f"({values[0]} + {values[1]}) − {values[2]} = {ans}."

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
    )
    validate_question(q)
    return q
