"""Phase 1b Year 4 Maths generators completing the DfE Year 4 programme of study:
- maths.four_operations
- maths.fractions_decimals
- maths.measures_conversion
- maths.shape_angles_symmetry
- maths.coordinates_translation
- maths.data_handling
"""
import itertools
import math
import random
from decimal import Decimal
from fractions import Fraction
from typing import Any

from app.generators.base import (
    build_fixed_mcq,
    build_text_mcq,
    deterministic_id,
    register_generator,
    validate_question,
)
from app.schemas.question import Option, Question, SvgBlock, TextBlock

_NAMES = [
    "Amira", "Oliver", "Maya", "Noah", "Priya", "Ethan", "Zara", "Leo",
    "Freya", "Tariq", "Isla", "Arthur", "Clara", "Sam", "Hannah", "Ben",
]


# ---------------------------------------------------------------------------
# 1. maths.four_operations
# ---------------------------------------------------------------------------

def _bar_model_svg(whole_label: str, part_labels: list[str]) -> SvgBlock:
    """Two-row White Rose / Atom style part-whole or equal-parts bar model SVG."""
    w, h = 280.0, 108.0
    x0, bar_w, bar_h = 20.0, 240.0, 34.0
    elems = [
        f'<svg viewBox="0 0 {w:.0f} {h:.0f}" xmlns="http://www.w3.org/2000/svg">',
        f'<rect x="2" y="2" width="{w - 4:.0f}" height="{h - 4:.0f}" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>',
        f'<rect x="{x0:.1f}" y="16" width="{bar_w:.1f}" height="{bar_h:.1f}" fill="#e0f2fe" stroke="#1e293b" stroke-width="2"/>',
        f'<text x="{x0 + bar_w / 2:.1f}" y="38" text-anchor="middle" font-size="15" font-weight="700" fill="#0f172a">{whole_label}</text>',
    ]
    n = len(part_labels)
    seg_w = bar_w / n
    fills = ["#fef3c7", "#dcfce7", "#f3e8ff", "#fce7f3", "#ffedd5"]
    for i, lbl in enumerate(part_labels):
        rx = x0 + i * seg_w
        fill = "#f8fafc" if lbl == "?" else fills[i % len(fills)]
        text_col = "#0369a1" if lbl == "?" else "#0f172a"
        elems.append(
            f'<rect x="{rx:.1f}" y="54" width="{seg_w:.1f}" height="{bar_h:.1f}" fill="{fill}" stroke="#1e293b" stroke-width="2"/>'
        )
        elems.append(
            f'<text x="{rx + seg_w / 2:.1f}" y="76" text-anchor="middle" font-size="14" font-weight="700" fill="{text_col}">{lbl}</text>'
        )
    elems.append("</svg>")
    alt = f"Bar model with whole {whole_label} on top and parts {', '.join(part_labels)} below"
    return SvgBlock(view_box=f"0 0 {w:.0f} {h:.0f}", markup="".join(elems), alt_text=alt)


@register_generator("maths.four_operations")
def gen_four_operations(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.four_operations"
    rule = "Line up place-value columns carefully when adding, subtracting, or multiplying, and multiply group counts for combination problems."
    name = rng.choice(_NAMES)
    prompt_blocks: list[Any] = []
    mcq_options: list[Option] | None = None
    mcq_ans_id: str | None = None

    if difficulty == 1:
        variant = rng.choice([
            "add4", "sub4", "factor_pair", "mental_sub_context", "reversed_equals", "bar_model_add_sub"
        ])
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
        elif variant == "mental_sub_context":
            if rng.random() < 0.5:
                total = rng.randint(135, 489)
                sub = rng.choice([20, 30, 40, 50, 60, 70, 80])
                ans = total - sub
                context = rng.choice([
                    f"An aeroplane has {total} seats. If {sub} seats are empty on a flight, how many seats are taken?",
                    f"A bookshop had {total} copies of a comic. After selling {sub} copies, how many are left?",
                    f"A theatre has {total} seats. If {sub} tickets are unsold, how many people are in the audience?",
                ])
                stem = context
                hints = [
                    f"Subtract {sub} from {total} mentally by taking away {sub // 10} tens.",
                    "Notice the ones digit stays the same when subtracting a multiple of 10!",
                    f"Work out {total} − {sub}.",
                ]
                explanation = f"{total} − {sub} = {ans}."
            else:
                total = rng.randint(215, 989)
                sub = rng.choice([30, 40, 50, 60, 70, 80, 90])
                ans = total - sub
                stem = f"Work out mentally:  {total} − {sub} ="
                hints = [
                    f"Count back in tens from {total}, {sub // 10} times.",
                    "Only the tens (and hundreds if crossing a hundred) change—the ones digit stays the same.",
                    f"Bridge through the nearest hundred if needed to work out {total} − {sub}.",
                ]
                explanation = f"Taking {sub // 10} tens from {total} gives {ans}."
        elif variant == "reversed_equals":
            # Reversed equals sign: e.g. 30 = 90 - ?  or  80 = ? + 30
            if rng.random() < 0.5:
                res = rng.randint(2, 7) * 10
                missing = rng.randint(2, 8) * 10
                whole = res + missing
                ans = missing
                stem = f"Complete the subtraction fact:\n\n{res} = {whole} − ?"
                distractors = [
                    (str(whole + res), "reversed_equals_error"),
                    (str(missing + 10), "column_regrouping_error"),
                    (str(max(10, missing - 10)), "column_regrouping_error"),
                    (str(whole), "reversed_equals_error"),
                    (str(missing + 20), "column_regrouping_error"),
                ]
                hints = [
                    "Read the equation carefully: the equals sign is on the left, so we need a number taken from "
                    f"{whole} that leaves {res}.",
                    f"Don't add {whole} and {res}! Find the difference: {whole} − {res}.",
                    f"{whole // 10} tens take away {missing // 10} tens leaves {res // 10} tens.",
                ]
                explanation = f"To leave {res} from {whole}, we subtract {whole} − {res} = {ans} (check: {whole} − {ans} = {res})."
            else:
                part = rng.randint(2, 7) * 10
                missing = rng.randint(3, 9) * 10
                whole = part + missing
                ans = missing
                stem = f"Complete the addition fact:\n\n{whole} = ? + {part}"
                distractors = [
                    (str(whole + part), "reversed_equals_error"),
                    (str(missing + 10), "column_regrouping_error"),
                    (str(max(10, missing - 10)), "column_regrouping_error"),
                    (str(part), "reversed_equals_error"),
                    (str(missing + 20), "column_regrouping_error"),
                ]
                hints = [
                    f"The total is on the left ({whole}). Ask: what number plus {part} makes {whole}?",
                    f"Use the inverse operation: subtract {part} from {whole}.",
                    f"Work out {whole} − {part}.",
                ]
                explanation = f"{whole} − {part} = {ans}, so {whole} = {ans} + {part}."
            mcq_options, mcq_ans_id = build_text_mcq(rng, str(ans), distractors, count=5)
        elif variant == "bar_model_add_sub":
            part1 = rng.randint(120, 480)
            part2 = rng.randint(115, 460)
            whole = part1 + part2
            if rng.random() < 0.5:
                ans = part2
                svg = _bar_model_svg(f"{whole:,}", [f"{part1:,}", "?"])
                hints = [
                    "The top bar shows the whole total; the two bottom bars add together to make that total.",
                    f"To find a missing part, subtract the known part from the whole.",
                    f"Work out {whole:,} − {part1:,}.",
                ]
                explanation = f"The missing part is {whole:,} − {part1:,} = {ans:,}."
            else:
                ans = whole
                svg = _bar_model_svg("?", [f"{part1:,}", f"{part2:,}"])
                hints = [
                    "The top bar is the whole—it equals both bottom parts added together.",
                    "Add the two parts on the bottom row.",
                    f"Work out {part1:,} + {part2:,}.",
                ]
                explanation = f"Adding the two parts gives the whole: {part1:,} + {part2:,} = {ans:,}."
            stem = "What is the missing number (?) in the bar model below?"
            prompt_blocks = [TextBlock(content=stem), svg]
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
        variant = rng.choice([
            "mul_3x1", "inverse_check", "missing_digit", "compensation", "bar_model_equal", "reversed_equals_3d"
        ])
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
        elif variant == "compensation":
            # Mental addition/subtraction using rounding and adjusting (e.g. 347 + 199 = 347 + 200 - 1)
            base = rng.randint(235, 785)
            round_h = rng.choice([100, 200, 300])
            adj = rng.choice([1, 2])
            near = round_h - adj
            if rng.random() < 0.5:
                ans = base + near
                stem = f"Use rounding to help you solve this addition mentally:  {base} + {near} ="
                hints = [
                    f"{near} is just {adj} less than {round_h}.",
                    f"Add {round_h} first ({base} + {round_h} = {base + round_h}), then subtract {adj}.",
                    f"Work out {base + round_h} − {adj}.",
                ]
                explanation = f"Round {near} up to {round_h}: {base} + {round_h} = {base + round_h}, then subtract {adj} to get {ans}."
            else:
                if base <= round_h + 20:
                    base += round_h
                ans = base - near
                stem = f"Use rounding to help you solve this subtraction mentally:  {base} − {near} ="
                hints = [
                    f"{near} is {adj} less than {round_h}.",
                    f"Subtract {round_h} first ({base} − {round_h} = {base - round_h}), then add {adj} back on because you took away {adj} too many.",
                    f"Work out {base - round_h} + {adj}.",
                ]
                explanation = f"Subtract {round_h} first: {base} − {round_h} = {base - round_h}, then add {adj} back to get {ans}."
        elif variant == "bar_model_equal":
            parts = rng.choice([3, 4, 5])
            each = rng.randint(14, 48)
            whole = parts * each
            if rng.random() < 0.5:
                ans = each
                svg = _bar_model_svg(f"{whole:,}", ["?"] * parts)
                stem = f"The bar model is split into {parts} equal parts. What is the value of one missing part (?)?"
                hints = [
                    f"All {parts} boxes on the bottom row are equal and add up to {whole:,}.",
                    f"Divide the total ({whole:,}) equally by {parts}.",
                    f"Work out {whole:,} ÷ {parts}.",
                ]
                explanation = f"Splitting {whole:,} into {parts} equal parts gives {whole:,} ÷ {parts} = {ans}."
            else:
                ans = whole
                svg = _bar_model_svg("?", [str(each)] * parts)
                stem = "What is the missing total (?) in the bar model below?"
                hints = [
                    f"There are {parts} equal parts of {each} on the bottom row.",
                    f"Multiply {each} by {parts} to find the whole bar on top.",
                    f"Work out {parts} × {each}.",
                ]
                explanation = f"{parts} equal parts of {each} make {parts} × {each} = {ans}."
            prompt_blocks = [TextBlock(content=stem), svg]
        elif variant == "reversed_equals_3d":
            res = rng.randint(14, 45) * 10
            missing = rng.randint(13, 42) * 10
            whole = res + missing
            ans = missing
            stem = f"Find the missing number:\n\n{res} = {whole} − ?"
            distractors = [
                (str(whole + res), "reversed_equals_error"),
                (str(missing + 100), "column_regrouping_error"),
                (str(max(10, missing - 100)), "column_regrouping_error"),
                (str(missing + 10), "column_regrouping_error"),
                (str(max(10, missing - 10)), "column_regrouping_error"),
            ]
            hints = [
                f"The equals sign is on the left: taking ? away from {whole} leaves {res}.",
                f"Subtract {res} from {whole} (do not add them!).",
                f"Work out {whole} − {res}.",
            ]
            explanation = f"{whole} − {res} = {ans}, so {res} = {whole} − {ans}."
            mcq_options, mcq_ans_id = build_text_mcq(rng, str(ans), distractors, count=5)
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
        variant = rng.choice(["correspondence", "two_step_hall", "bar_model_two_step"])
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
        elif variant == "bar_model_two_step":
            p1 = rng.randint(145, 380)
            p2 = rng.randint(135, 360)
            p3 = rng.randint(120, 340)
            whole = p1 + p2 + p3
            ans = p3
            svg = _bar_model_svg(f"{whole:,}", [f"{p1:,}", f"{p2:,}", "?"])
            stem = "What is the missing number (?) in this three-part bar model?"
            prompt_blocks = [TextBlock(content=stem), svg]
            hints = [
                "This is a two-step bar model—add the two known parts on the bottom first.",
                f"Step 1: {p1:,} + {p2:,} = {p1 + p2:,}.",
                f"Step 2: subtract {p1 + p2:,} from the whole ({whole:,}).",
            ]
            explanation = f"Known parts = {p1:,} + {p2:,} = {p1 + p2:,}. Missing part = {whole:,} − {p1 + p2:,} = {ans:,}."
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

    if mcq_options is not None and mcq_ans_id is not None:
        q = Question(
            id=deterministic_id(skill_id, difficulty, seed),
            skill_id=skill_id,
            subject="maths",
            year_band="Y4",
            difficulty=difficulty,
            seed=seed,
            interaction="mcq",
            prompt=prompt_blocks or [TextBlock(content=stem)],
            options=mcq_options,
            answer=mcq_ans_id,
            hints=hints,
            explanation=explanation,
            rule_summary=rule,
        )
    else:
        q = Question(
            id=deterministic_id(skill_id, difficulty, seed),
            skill_id=skill_id,
            subject="maths",
            year_band="Y4",
            difficulty=difficulty,
            seed=seed,
            interaction="numeric",
            prompt=prompt_blocks or [TextBlock(content=stem)],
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


_WALL_COMBOS = [
    (n, d, f) for d in range(2, 7) for n in range(1, d) for f in range(2, 7) if d * f <= 12
]
_KEY_FRACTIONS = [(1, 2), (1, 4), (3, 4)]


def _dec_str(v: Fraction) -> str:
    return format((Decimal(v.numerator) / Decimal(v.denominator)).normalize(), "f")


def _money(pence: int) -> str:
    return f"£{pence // 100}.{pence % 100:02d}"


def _fraction_decimal_question(rng: random.Random) -> tuple[str, str, list[tuple[str, str]], list[str], str]:
    """Tenths, hundredths and the key Year 4 facts, asked in either direction."""
    kind = rng.choice(["tenths", "tenths", "hundredths", "key"])
    if kind == "tenths":
        n, d = rng.randint(1, 9), 10
    elif kind == "hundredths":
        n, d = rng.choice([x for x in range(1, 100) if x % 10]), 100
    else:
        n, d = rng.choice(_KEY_FRACTIONS)
    value = Fraction(n, d)
    frac_str, dec = f"{n}/{d}", _dec_str(value)
    tag = "decimal_place_value_error"
    hundredths = int(value * 100)

    if rng.random() < 0.5:
        stem = f"Which decimal is equivalent to the fraction {frac_str}?"
        ans = dec
        cands = [
            value / 10, value * 10, value + Fraction(1, 10), value - Fraction(1, 10),
            value + Fraction(1, 100), value - Fraction(1, 100),
        ]
        wrong = [_dec_str(c) for c in cands if 0 < c != value]
        if kind == "key":
            wrong = [f"0.{n}{d}", f"0.{d}", *wrong]
        distractors = [(w, tag) for w in wrong if Decimal(w) != Decimal(dec)]
        hints = [
            "Think of how many tenths or hundredths make up this fraction.",
            "Key Year 4 facts: 1/4 = 0.25, 1/2 = 0.5, 3/4 = 0.75, and 1/10 = 0.1.",
            f"{frac_str} is the same as {hundredths} hundredths.",
        ]
        explanation = f"{frac_str} = {hundredths} hundredths = {dec}."
    else:
        stem = f"Which fraction is equal to {dec}?"
        ans = frac_str
        pv_cands = [
            f"{hundredths}/1000", f"{hundredths}/10", f"1/{hundredths}", f"{hundredths // 10}/10",
            f"{hundredths + 1}/100", f"{hundredths - 1}/100", f"{100 - hundredths}/100",
            f"{(hundredths % 10) * 10 + hundredths // 10}/100",
        ]
        rng.shuffle(pv_cands)
        if kind == "key":
            simple_cands = [
                c for c in ("1/2", "1/4", "3/4", "1/5", "2/5", "3/5", "1/3", "2/3")
                if Fraction(*map(int, c.split("/"))) != value
            ]
            rng.shuffle(simple_cands)
            cands = simple_cands[:2] + pv_cands
        else:
            cands = pv_cands
        distractors = []
        for c in cands:
            num, den = (int(p) for p in c.split("/"))
            if num > 0 and Fraction(num, den) != value:
                distractors.append((c, tag))
        hints = [
            "The first digit after the point is tenths; the second is hundredths.",
            "Key Year 4 facts: 0.25 = 1/4, 0.5 = 1/2, 0.75 = 3/4, and 0.1 = 1/10.",
            f"{dec} is {hundredths} hundredths.",
        ]
        explanation = f"{dec} is {hundredths} hundredths, which equals {frac_str}."
    return stem, ans, distractors, hints, explanation


@register_generator("maths.fractions_decimals")
def gen_fractions_decimals(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.fractions_decimals"
    rule = "Equivalent fractions multiply or divide top and bottom by the same number; dividing by 10 or 100 shifts digits right into tenths and hundredths."
    prompt_blocks: list[Any] = []

    if difficulty == 1:
        if rng.random() < 0.5:
            # Equivalent fractions with SVG fraction wall
            num1, den1, factor = rng.choice(_WALL_COMBOS)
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
            stem, ans_str, distractors, hints, explanation = _fraction_decimal_question(rng)
            prompt_blocks = [TextBlock(content=stem)]
    elif difficulty == 2:
        variant = rng.choice(["same_den_add_sub", "div_10_100", "sub_from_whole"])
        if variant == "sub_from_whole":
            den = rng.choice([5, 6, 7, 8, 9, 10, 12])
            num = rng.randint(1, den - 1)
            ans_n = den - num
            ans_str = f"{ans_n}/{den}"
            stem = f"Work out:  1 − {num}/{den} ="
            prompt_blocks = [TextBlock(content=stem)]
            distractors = [
                (f"{num}/{den}", "wrong_operation_add_sub"),
                (f"{ans_n + 1}/{den}", "equivalent_fraction_error"),
                (f"{max(1, ans_n - 1)}/{den}", "equivalent_fraction_error"),
                (f"1/{den}", "equivalent_fraction_error"),
                (f"{den + num}/{den}", "wrong_operation_add_sub"),
                (f"{ans_n}/{den * 2}", "equivalent_fraction_error"),
            ]
            hints = [
                f"Rewrite 1 whole as a fraction with denominator {den}: 1 = {den}/{den}.",
                f"Now subtract {num}/{den} from {den}/{den}.",
                f"{den} − {num} = {ans_n}, over {den}.",
            ]
            explanation = f"1 = {den}/{den}, so {den}/{den} − {num}/{den} = {ans_n}/{den}."
        elif variant == "same_den_add_sub":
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
                    (f"{a}/{den}", "wrong_operation_add_sub"),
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
        variant = rng.choice(["compare_2dp", "round_1dp", "money", "make_whole_decimal"])
        if variant == "make_whole_decimal":
            h = rng.choice([x for x in range(11, 89) if x % 10 != 0])
            comp = 100 - h
            ans_str = f"0.{comp:02d}"
            # Classic Year 4 mistake: tenths sum to 10 AND hundredths sum to 10 (e.g. 0.63 + 0.47 = 1.10)
            over_ten = min(99, comp + 10)
            under_ten = max(1, comp - 10)
            stem = f"What decimal must be added to 0.{h:02d} to make 1 whole?  (0.{h:02d} + ? = 1)"
            prompt_blocks = [TextBlock(content=stem)]
            distractors = [
                (f"0.{over_ten:02d}", "decimal_bond_to_one_error"),
                (f"0.{under_ten:02d}", "decimal_bond_to_one_error"),
                (f"0.{comp + 1:02d}", "decimal_bond_to_one_error"),
                (f"0.{max(1, comp - 1):02d}", "decimal_bond_to_one_error"),
                (f"1.{comp:02d}", "decimal_place_value_error"),
            ]
            hints = [
                f"Think of 1 whole as 100 hundredths: how many hundredths from {h} up to 100?",
                f"Count on from {h} to the next ten ({((h // 10) + 1) * 10}), then up to 100.",
                f"Watch out! 0.{h:02d} + 0.{over_ten:02d} makes 1.10, not 1.00.",
            ]
            explanation = f"{h} hundredths + {comp} hundredths = 100 hundredths = 1, so 0.{h:02d} + {ans_str} = 1."
        elif variant == "compare_2dp":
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
                "Look for the largest tenths digit first—then break any tie using the hundredths digit.",
            ]
            explanation = f"Comparing tenths then hundredths, {largest} is the largest decimal."
        elif variant == "round_1dp":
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
        else:
            name = rng.choice(_NAMES)
            item1, item2 = rng.sample(
                ["pencil case", "notebook", "glue stick", "ruler", "comic", "badge", "keyring", "sketch pad"], 2
            )
            prompt_blocks = []
            if rng.random() < 0.5:
                pence1 = rng.randint(25, 95)
                pence2 = rng.randint(max(15, 105 - pence1), 95)
                p1 = rng.randint(1, 4) * 100 + pence1
                p2 = rng.randint(1, 3) * 100 + pence2
                total = p1 + p2
                stem = (
                    f"{name} buys a {item1} for {_money(p1)} and a {item2} for {_money(p2)}. "
                    f"How much does {name} spend altogether?"
                )
                ans_str = _money(total)
                distractors = [
                    (_money(total - 100), "column_regrouping_error"),
                    (f"£{p1 // 100 + p2 // 100}.{pence1 + pence2}", "money_pounds_pence_error"),
                    (_money(total + 100), "column_regrouping_error"),
                    (_money(total + 10), "column_regrouping_error"),
                    (_money(total - 10), "column_regrouping_error"),
                ]
                hints = [
                    "Line up the decimal points, then add the pence first.",
                    f"{pence1}p + {pence2}p is more than 100p, so exchange 100p for £1.",
                    f"Add the pounds, then the pence: {_money(p1)} + {_money(p2)}.",
                ]
                explanation = f"{_money(p1)} + {_money(p2)} = {ans_str} (the pence make more than £1, so carry £1)."
            else:
                paid = rng.choice([500, 1000])
                price = rng.randint(115, paid - 115)
                while price % 10 == 0:
                    price += 3
                change = paid - price
                stem = (
                    f"{name} buys a {item1} for {_money(price)} and pays with a £{paid // 100} note. "
                    f"How much change should {name} get?"
                )
                ans_str = _money(change)
                naive = (paid // 100 - price // 100) * 100 + abs(price % 100)
                distractors = [
                    (_money(naive), "column_regrouping_error"),
                    (_money(paid + price), "wrong_change_subtraction"),
                    (_money(change + 100), "column_regrouping_error"),
                    (_money(change + 10), "column_regrouping_error"),
                    (_money(change - 10), "column_regrouping_error"),
                ]
                hints = [
                    "Change means subtract the price from the money paid.",
                    f"Count on from {_money(price)} to the next whole pound, then on to £{paid // 100}.",
                    f"Work out £{paid // 100}.00 − {_money(price)}.",
                ]
                explanation = f"£{paid // 100}.00 − {_money(price)} = {ans_str}."
            prompt_blocks = [TextBlock(content=stem)]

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


_L1_CONVERSIONS = [
    ("km", "m", 1000, 2, 9, "kilometres", "metres", "'Kilo' means one thousand."),
    ("m", "cm", 100, 2, 12, "metres", "centimetres", "'Centi' means one hundredth (100 cm in 1 m)."),
    ("cm", "mm", 10, 3, 25, "centimetres", "millimetres", "A ruler has 10 tiny mm marks inside every 1 cm."),
    ("kg", "g", 1000, 2, 8, "kilograms", "grams", "'Kilo' means one thousand."),
    ("l", "ml", 1000, 2, 7, "litres", "millilitres", "'Milli' means one thousandth (1,000 ml in 1 litre)."),
]
_MIXED_COMPARE = [
    # (big, small, factor, noun, small_name, sentence template)
    ("m", "cm", 100, "ribbon", "centimetres", "{who}'s ribbon is {amount} long."),
    ("kg", "g", 1000, "parcel", "grams", "{who}'s parcel weighs {amount}."),
    ("l", "ml", 1000, "jug of juice", "millilitres", "{who}'s jug holds {amount} of juice."),
]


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
        big, small, factor, lo, hi, big_name, small_name, prefix_hint = rng.choice(_L1_CONVERSIONS)
        n = rng.randint(lo, hi)
        if rng.random() < 0.5:
            ans, unit = n * factor, small
            stem = f"Convert {n} {big_name} into {small_name} ({small})."
            hints = [prefix_hint, f"1 {big} = {factor:,} {small}.", f"Multiply {n} by {factor:,}."]
            explanation = f"{n} {big} × {factor:,} = {ans:,} {small}."
        else:
            ans, unit = n, big
            stem = f"Convert {n * factor:,} {small_name} into {big_name} ({big})."
            hints = [
                prefix_hint,
                f"1 {big} = {factor:,} {small}. Going to a bigger unit means dividing.",
                f"Divide {n * factor:,} by {factor:,}.",
            ]
            explanation = f"{n * factor:,} {small} ÷ {factor:,} = {n} {big}."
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
        sub = rng.choice(["ribbon_m_cm", "jug_l_ml", "parcel_kg_g", "compare_mixed"])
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
        elif sub == "parcel_kg_g":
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
        else:
            big, small, factor, noun, small_name, sentence = rng.choice(_MIXED_COMPARE)
            other = rng.choice([nm for nm in _NAMES if nm != name])
            a_big = rng.randint(1, 3)
            a_small = rng.randint(5, 95) if factor == 100 else rng.randint(2, 38) * 25
            a_total = a_big * factor + a_small
            diff = rng.randint(10, 90) if factor == 100 else rng.randint(2, 36) * 25
            b_total = a_total + rng.choice([-1, 1]) * diff
            ans, unit = diff, small
            stem = (
                sentence.format(who=name, amount=f"{a_big} {big} {a_small} {small}")
                + " "
                + sentence.format(who=other, amount=f"{b_total:,} {small}")
                + f" What is the difference between the two, in {small_name} ({small})?"
            )
            hints = [
                f"Change {a_big} {big} {a_small} {small} into {small} first.",
                f"{a_big} {big} = {a_big * factor:,} {small}, so {name}'s is {a_total:,} {small}.",
                f"Subtract the smaller amount from the larger: {max(a_total, b_total):,} − {min(a_total, b_total):,}.",
            ]
            explanation = (
                f"{a_big} {big} {a_small} {small} = {a_total:,} {small}. "
                f"The difference from {b_total:,} {small} is {diff} {small}."
            )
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

_SHAPE_FILLS = ["#e0f2fe", "#fef3c7", "#dcfce7", "#f3e8ff", "#fce7f3"]


def _scalene_ok(pts: list[tuple[float, float]]) -> bool:
    sides = sorted(math.dist(pts[i], pts[(i + 1) % 3]) for i in range(3))
    if sides[1] / sides[0] < 1.15 or sides[2] / sides[1] < 1.15:
        return False
    return all(not 78 <= a <= 102 for a in _triangle_angles(pts))


def _triangle_angles(pts: list[tuple[float, float]]) -> list[float]:
    out = []
    for i in range(3):
        a, b, c = pts[i], pts[(i + 1) % 3], pts[(i + 2) % 3]
        v1 = (b[0] - a[0], b[1] - a[1])
        v2 = (c[0] - a[0], c[1] - a[1])
        cosv = (v1[0] * v2[0] + v1[1] * v2[1]) / (math.hypot(*v1) * math.hypot(*v2))
        out.append(math.degrees(math.acos(max(-1.0, min(1.0, cosv)))))
    return out


def _shape_outline(rng: random.Random, name: str) -> tuple[list[tuple[float, float]], dict[int, int], list[int]]:
    """Return (points, side_ticks {side_index: tick_count}, right_angle_corner_indices) in local units."""
    if name == "Equilateral triangle":
        return [(0, 0), (1, 0), (0.5, math.sqrt(3) / 2)], {0: 1, 1: 1, 2: 1}, []
    if name == "Isosceles triangle":
        # Apex angle kept well away from 60° (looks equilateral) and 90° (looks right-angled).
        h = rng.choice([0.3, 0.35, 1.1, 1.3, 1.5, 1.8])
        return [(0, 0), (1, 0), (0.5, h)], {1: 1, 2: 1}, []
    if name == "Right-angled triangle":
        # Unequal legs, so it is not also isosceles.
        b = rng.choice([0.5, 0.6, 0.7, 1.4, 1.6, 1.8])
        return [(0, 0), (1, 0), (0, b)], {}, [0]
    if name == "Scalene triangle":
        while True:
            p = (rng.uniform(-0.3, 1.3), rng.uniform(0.35, 1.2))
            pts = [(0.0, 0.0), (1.0, 0.0), p]
            if _scalene_ok(pts):
                return pts, {}, []
    if name == "Square":
        return [(0, 0), (1, 0), (1, 1), (0, 1)], {0: 1, 1: 1, 2: 1, 3: 1}, [0]
    if name == "Rectangle":
        h = rng.choice([0.4, 0.5, 0.6])
        return [(0, 0), (1, 0), (1, h), (0, h)], {0: 1, 2: 1, 1: 2, 3: 2}, [0]
    if name == "Rhombus":
        d2 = rng.choice([0.5, 0.6, 0.7])
        return [(-0.5, 0), (0, -d2 / 2), (0.5, 0), (0, d2 / 2)], {0: 1, 1: 1, 2: 1, 3: 1}, []
    if name == "Parallelogram":
        h = rng.choice([0.45, 0.5, 0.55])
        o = rng.choice([0.3, 0.35, 0.4])
        return [(0, 0), (1, 0), (1 + o, h), (o, h)], {0: 1, 2: 1, 1: 2, 3: 2}, []
    if name == "Trapezium":
        t = rng.choice([0.4, 0.5, 0.55])
        h = rng.choice([0.45, 0.55])
        x = rng.uniform(0.05, 0.95 - t)
        return [(0, 0), (1, 0), (x + t, h), (x, h)], {}, []
    sides = 5 if name == "Regular pentagon" else 6
    pts = [(math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides)) for k in range(sides)]
    return pts, {k: 1 for k in range(sides)}, []


def _geometry_shape_svg(rng: random.Random, shape_name: str, alt_text: str = "Shape for this question") -> SvgBlock:
    """Seeded polygon drawn in a random orientation with equal-side ticks and right-angle marks."""
    pts, ticks, right_corners = _shape_outline(rng, shape_name)
    theta = math.radians(rng.choice([0, 0, 30, 45, 90, 135, 180, 210, 270, 315]))
    rot = [(x * math.cos(theta) - y * math.sin(theta), x * math.sin(theta) + y * math.cos(theta)) for x, y in pts]
    xs, ys = [p[0] for p in rot], [p[1] for p in rot]
    scale = min(140 / (max(xs) - min(xs)), 100 / (max(ys) - min(ys)))
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    P = [(90 + (x - cx) * scale, 70 + (y - cy) * scale) for x, y in rot]

    elems = [
        f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in P)}" fill="{rng.choice(_SHAPE_FILLS)}" '
        'stroke="#1e293b" stroke-width="2.6" stroke-linejoin="round"/>'
    ]
    n = len(P)
    for side, count in ticks.items():
        a, b = P[side], P[(side + 1) % n]
        length = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        nx, ny = -dy, dx
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        for k in range(count):
            off = (k - (count - 1) / 2) * 4.5
            tx, ty = mx + dx * off, my + dy * off
            elems.append(
                f'<line x1="{tx - nx * 5:.1f}" y1="{ty - ny * 5:.1f}" x2="{tx + nx * 5:.1f}" y2="{ty + ny * 5:.1f}" '
                'stroke="#0284c7" stroke-width="2"/>'
            )
    for i in right_corners:
        c, a, b = P[i], P[(i + 1) % n], P[(i - 1) % n]
        ux, uy = (a[0] - c[0]) / math.dist(a, c), (a[1] - c[1]) / math.dist(a, c)
        vx, vy = (b[0] - c[0]) / math.dist(b, c), (b[1] - c[1]) / math.dist(b, c)
        s = 11
        elems.append(
            f'<polyline points="{c[0] + ux * s:.1f},{c[1] + uy * s:.1f} {c[0] + (ux + vx) * s:.1f},{c[1] + (uy + vy) * s:.1f} '
            f'{c[0] + vx * s:.1f},{c[1] + vy * s:.1f}" fill="none" stroke="#0284c7" stroke-width="2"/>'
        )
    markup = (
        '<svg viewBox="0 0 180 140" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="2" y="2" width="176" height="136" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>'
        + "".join(elems)
        + "</svg>"
    )
    return SvgBlock(view_box="0 0 180 140", markup=markup, alt_text=alt_text)


def _angle_elems(ox: float, oy: float, base_deg: float, deg: int, arm1: float, arm2: float, label: str | None) -> str:
    r1, r2 = math.radians(base_deg), math.radians(base_deg + deg)
    x1, y1 = ox + arm1 * math.cos(r1), oy - arm1 * math.sin(r1)
    x2, y2 = ox + arm2 * math.cos(r2), oy - arm2 * math.sin(r2)
    arc_r = min(18.0, arm1 * 0.45, arm2 * 0.45)
    if deg == 90:
        ux, uy = math.cos(r1), -math.sin(r1)
        vx, vy = math.cos(r2), -math.sin(r2)
        s = 11
        mark = (
            f'<polyline points="{ox + ux * s:.1f},{oy + uy * s:.1f} {ox + (ux + vx) * s:.1f},{oy + (uy + vy) * s:.1f} '
            f'{ox + vx * s:.1f},{oy + vy * s:.1f}" fill="none" stroke="#0284c7" stroke-width="2.2"/>'
        )
    else:
        ax1, ay1 = ox + arc_r * math.cos(r1), oy - arc_r * math.sin(r1)
        ax2, ay2 = ox + arc_r * math.cos(r2), oy - arc_r * math.sin(r2)
        mark = (
            f'<path d="M {ax1:.1f} {ay1:.1f} A {arc_r:.1f} {arc_r:.1f} 0 0 0 {ax2:.1f} {ay2:.1f}" '
            'fill="none" stroke="#0284c7" stroke-width="2.4"/>'
        )
    out = (
        f'<line x1="{ox:.1f}" y1="{oy:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="#1e293b" stroke-width="3" stroke-linecap="round"/>'
        f'<line x1="{ox:.1f}" y1="{oy:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#1e293b" stroke-width="3" stroke-linecap="round"/>'
        f'{mark}<circle cx="{ox:.1f}" cy="{oy:.1f}" r="3.5" fill="#1e293b"/>'
    )
    if label:
        out += f'<text x="{ox:.1f}" y="{oy + 20:.1f}" text-anchor="middle" font-size="14" font-weight="700" fill="#1e293b">{label}</text>'
    return out


def _angle_svg(rng: random.Random, deg: int) -> SvgBlock:
    base = rng.choice([0, 0, 10, 20, 30, -10])
    ox = 90 - 30 * math.cos(math.radians(base + deg / 2))
    oy = 75 + 30 * math.sin(math.radians(base + deg / 2))
    body = _angle_elems(ox, oy, base, deg, rng.uniform(55, 75), rng.uniform(55, 75), None)
    markup = (
        '<svg viewBox="0 0 180 150" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="2" y="2" width="176" height="146" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>'
        f"{body}</svg>"
    )
    return SvgBlock(view_box="0 0 180 150", markup=markup, alt_text="An angle made by two straight lines")


def _three_angles_svg(rng: random.Random, angles: list[tuple[str, int]]) -> SvgBlock:
    parts = []
    for i, (label, deg) in enumerate(angles):
        # Arm lengths are random so that longer arms do not mean a bigger angle.
        parts.append(_angle_elems(54 + i * 108, 92, 0, deg, rng.uniform(26, 44), rng.uniform(26, 44), label))
    markup = (
        '<svg viewBox="0 0 330 125" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="2" y="2" width="326" height="121" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>'
        + "".join(parts)
        + "</svg>"
    )
    return SvgBlock(view_box="0 0 330 125", markup=markup, alt_text="Three angles labelled P, Q and R")


_SYM_COLS, _SYM_ROWS = 6, 4


def _symmetry_grid_svg(cells: set[tuple[int, int]], cell: float, show_mirror: bool) -> SvgBlock:
    pad = 6.0
    w, h = _SYM_COLS * cell + 2 * pad, _SYM_ROWS * cell + 2 * pad
    elems = [f'<rect x="1" y="1" width="{w - 2:.1f}" height="{h - 2:.1f}" rx="6" fill="#ffffff" stroke="#e2e8f0"/>']
    for c, r in sorted(cells):
        elems.append(f'<rect x="{pad + c * cell:.1f}" y="{pad + r * cell:.1f}" width="{cell:.1f}" height="{cell:.1f}" fill="#38bdf8"/>')
    for c in range(_SYM_COLS + 1):
        elems.append(f'<line x1="{pad + c * cell:.1f}" y1="{pad:.1f}" x2="{pad + c * cell:.1f}" y2="{pad + _SYM_ROWS * cell:.1f}" stroke="#94a3b8" stroke-width="1"/>')
    for r in range(_SYM_ROWS + 1):
        elems.append(f'<line x1="{pad:.1f}" y1="{pad + r * cell:.1f}" x2="{pad + _SYM_COLS * cell:.1f}" y2="{pad + r * cell:.1f}" stroke="#94a3b8" stroke-width="1"/>')
    mx = pad + (_SYM_COLS / 2) * cell
    dash = ' stroke-dasharray="5 3"' if show_mirror else ""
    elems.append(f'<line x1="{mx:.1f}" y1="{pad - 4:.1f}" x2="{mx:.1f}" y2="{pad + _SYM_ROWS * cell + 4:.1f}" stroke="#dc2626" stroke-width="2.4"{dash}/>')
    vb = f"0 0 {w:.0f} {h:.0f}"
    markup = f'<svg viewBox="{vb}" xmlns="http://www.w3.org/2000/svg">' + "".join(elems) + "</svg>"
    return SvgBlock(view_box=vb, markup=markup, alt_text="Squared grid pattern with a vertical mirror line")


def _gen_symmetry_completion(rng: random.Random) -> tuple[list[Any], list[Option], str, list[str], str]:
    half = _SYM_COLS // 2
    while True:
        left = set(rng.sample([(c, r) for c in range(half) for r in range(_SYM_ROWS)], rng.randint(3, 5)))
        mirror = {(_SYM_COLS - 1 - c, r) for c, r in left}
        translate = {(c + half, r) for c, r in left}
        if mirror != translate:
            break
    right_free = [(c, r) for c in range(half, _SYM_COLS) for r in range(_SYM_ROWS)]
    candidates: list[tuple[set[tuple[int, int]], str]] = [
        (translate, "translated_not_reflected"),
        ({(c, _SYM_ROWS - 1 - r) for c, r in mirror}, "wrong_mirror_axis"),
    ]
    for cell_ in sorted(mirror):
        for alt in right_free:
            if alt not in mirror and abs(alt[0] - cell_[0]) + abs(alt[1] - cell_[1]) == 1:
                candidates.append(((mirror - {cell_}) | {alt}, "symmetry_line_miscount"))
    for cell_ in sorted(mirror):
        candidates.append((mirror - {cell_}, "symmetry_line_miscount"))

    picked: list[tuple[set[tuple[int, int]], str | None]] = [(mirror, None)]
    seen = [frozenset(mirror)]
    for cells, tag in candidates[:2]:
        if frozenset(cells) not in seen:
            picked.append((cells, tag))
            seen.append(frozenset(cells))
    rest = candidates[2:]
    rng.shuffle(rest)
    for cells, tag in rest:
        if len(picked) == 5:
            break
        if frozenset(cells) not in seen:
            picked.append((cells, tag))
            seen.append(frozenset(cells))
    rng.shuffle(picked)

    labels = ["A", "B", "C", "D", "E"]
    options = [
        Option(id=lbl, content=_symmetry_grid_svg(left | cells, 11.0, False), distractor_tag=tag)
        for lbl, (cells, tag) in zip(labels, picked)
    ]
    answer = next(o.id for o in options if o.distractor_tag is None)
    prompt = [
        TextBlock(content="The dotted red line is a mirror line. Which picture shows the pattern completed so that it is symmetrical?"),
        _symmetry_grid_svg(left, 20.0, True),
    ]
    hints = [
        "Each shaded square must have a partner square the same distance from the mirror line on the other side.",
        "A reflection flips the pattern; it does not just slide it across.",
        "Start with the square closest to the mirror line—its reflection must touch the mirror line too.",
    ]
    explanation = "Every shaded square is reflected to the square the same distance away on the other side of the mirror line, in the same row."
    return prompt, options, answer, hints, explanation


_TRIANGLES = ["Equilateral triangle", "Isosceles triangle", "Scalene triangle", "Right-angled triangle"]
_QUADS = ["Square", "Rectangle", "Rhombus", "Parallelogram", "Trapezium"]
# Names that are also true of the drawn triangle, so they can never be offered as wrong answers.
_TRIANGLE_ALSO_TRUE = {
    "Equilateral triangle": {"Isosceles triangle"},
    "Right-angled triangle": {"Scalene triangle"},
}
_SHAPE_WHY = {
    "Equilateral triangle": "All 3 sides are equal (shown by the matching tick marks).",
    "Isosceles triangle": "Exactly 2 sides are equal (shown by the 2 matching tick marks).",
    "Right-angled triangle": "One corner has the square right-angle symbol (90°).",
    "Scalene triangle": "All 3 sides have different lengths and there is no right angle.",
    "Square": "It has 4 equal sides and 4 right angles.",
    "Rectangle": "It has 4 right angles, and only its opposite sides are equal.",
    "Rhombus": "It has 4 equal sides but no right angles.",
    "Parallelogram": "It has 2 pairs of parallel sides, opposite sides equal, and no right angles.",
    "Trapezium": "It has exactly 1 pair of parallel sides.",
}


def _article(word: str) -> str:
    return "an" if word[:1].lower() in "aeiou" else "a"


@register_generator("maths.shape_angles_symmetry")
def gen_shape_angles_symmetry(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "maths.shape_angles_symmetry"
    rule = "Acute angles are smaller than a right angle (90°) and obtuse angles are between 90° and 180°; a line of symmetry folds a shape into two matching halves."
    options: list[Option] | None = None

    if difficulty == 1:
        if rng.random() < 0.5:
            ans_str = rng.choice(_TRIANGLES)
            excluded = _TRIANGLE_ALSO_TRUE.get(ans_str, set())
            distractors = [(n, "shape_property_confusion") for n in _TRIANGLES if n != ans_str and n not in excluded]
            distractors += [(n, "shape_property_confusion") for n in ("Square", "Rectangle", "Regular pentagon")]
            stem = "What is the most exact name for this shape?"
            hints = [
                "Check the tick marks on the sides and look for a square right-angle corner.",
                "Equilateral = 3 equal sides; Isosceles = 2 equal sides; Scalene = no equal sides; Right-angled = one 90° corner.",
                _SHAPE_WHY[ans_str],
            ]
        else:
            ans_str = rng.choice(_QUADS)
            distractors = [(n, "shape_property_confusion") for n in _QUADS if n != ans_str]
            stem = "What is the most exact name for this quadrilateral?"
            hints = [
                "Look at the tick marks (equal sides), the right-angle marks, and which sides are parallel.",
                "A square is a special rectangle AND a special rhombus, so choose the name that fits it most exactly.",
                _SHAPE_WHY[ans_str],
            ]
        svg = _geometry_shape_svg(rng, ans_str)
        explanation = f"This is {_article(ans_str)} {ans_str.lower()}: {_SHAPE_WHY[ans_str]}"
        prompt_blocks: list[Any] = [TextBlock(content=stem), svg]
    elif difficulty == 2:
        if rng.random() < 0.5:
            deg = rng.choice([90, *range(20, 75, 5), *range(110, 170, 5)])
            if deg < 90:
                ans_str, why = "Acute angle", "it is smaller than a right angle (90°)"
            elif deg == 90:
                ans_str, why = "Right angle", "it makes an exact square corner (90°)"
            else:
                ans_str, why = "Obtuse angle", "it is bigger than a right angle (90°) but smaller than a straight line (180°)"
            stem = "Classify the angle shown in the diagram below."
            prompt_blocks = [TextBlock(content=stem), _angle_svg(rng, deg)]
            distractors = [
                (lbl, "angle_type_confusion")
                for lbl in ["Acute angle", "Right angle", "Obtuse angle", "Straight angle (180°)", "Full turn (360°)"]
                if lbl != ans_str
            ]
            hints = [
                "Compare the opening to the square corner of a page (a 90° right angle).",
                rule,
                "Ask: is this opening tighter than 90°, exactly 90°, or wider than 90°?",
            ]
            explanation = f"This is {_article(ans_str)} {ans_str.lower()} because {why}."
        else:
            while True:
                degs = rng.sample(range(25, 180, 5), 3)
                s = sorted(degs)
                if s[1] - s[0] >= 25 and s[2] - s[1] >= 25:
                    break
            labelled = list(zip(["P", "Q", "R"], degs))
            order = [lbl for lbl, _ in sorted(labelled, key=lambda t: t[1])]
            ans_str = ", ".join(order)
            perms = [", ".join(p) for p in itertools.permutations(["P", "Q", "R"])]
            reverse = ", ".join(reversed(order))
            distractors = [(reverse, "angle_size_order_error")]
            distractors += [(p, "angle_size_order_error") for p in perms if p not in (ans_str, reverse)]
            stem = "Put angles P, Q and R in order of size, starting with the SMALLEST."
            prompt_blocks = [TextBlock(content=stem), _three_angles_svg(rng, labelled)]
            hints = [
                "The size of an angle is how far it turns between the two lines—not how long the lines are.",
                "Compare each angle with a right angle (a square corner): is it smaller or bigger?",
                f"The smallest turn is angle {order[0]}.",
            ]
            explanation = (
                f"Angle {order[0]} has the smallest turn and angle {order[2]} the largest, "
                f"so the order is {ans_str}. Line length does not change the size of an angle."
            )
    else:
        if rng.random() < 0.5:
            sym_bank = [
                ("Square", 4, "A square folds onto itself vertically, horizontally and along both diagonals (4 lines)."),
                ("Rectangle", 2, "A rectangle that is not a square has 2 lines of symmetry—its diagonals are NOT lines of symmetry."),
                ("Rhombus", 2, "A rhombus has 2 lines of symmetry, along its diagonals."),
                ("Equilateral triangle", 3, "An equilateral triangle has 3 lines of symmetry, one from each corner."),
                ("Isosceles triangle", 1, "An isosceles triangle has 1 line of symmetry, through the corner between the equal sides."),
                ("Regular pentagon", 5, "A regular pentagon has 5 lines of symmetry."),
                ("Regular hexagon", 6, "A regular hexagon has 6 lines of symmetry."),
                ("Parallelogram", 0, "A parallelogram with no right angles has 0 lines of symmetry—no fold makes the halves match."),
                ("Scalene triangle", 0, "A scalene triangle has 3 different sides and 0 lines of symmetry."),
            ]
            shape_name, lines_count, why = rng.choice(sym_bank)
            stem = f"How many lines of symmetry does this {shape_name.lower()} have?"
            prompt_blocks = [TextBlock(content=stem), _geometry_shape_svg(rng, shape_name, f"A {shape_name.lower()}")]
            ans_str = str(lines_count)
            distractors = [(str(c), "symmetry_line_miscount") for c in range(7) if c != lines_count]
            rng.shuffle(distractors)
            hints = [
                "Imagine folding the shape along a straight line so both halves land exactly on top of each other.",
                "The shape may be turned, so try folds in every direction, not just up-down and across.",
                "Remember: a rectangle's diagonals do NOT fold it symmetrically.",
            ]
            explanation = why
        else:
            prompt_blocks, options, ans_id, hints, explanation = _gen_symmetry_completion(rng)

    if options is None:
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
    fixed_entries: list[tuple[str, str | None]] | None = None

    if difficulty == 1 and rng.random() < 0.5:
        # Locate a point from its coordinates (the reverse of reading them).
        x = rng.randint(1, 6)
        y = rng.choice([v for v in range(1, 7) if v != x])
        spots = {(x, y), (y, x)}
        while len(spots) < 5:
            spots.add((rng.randint(0, 6), rng.randint(0, 6)))
        labels = ["P", "Q", "R", "S", "T"]
        rng.shuffle(labels)
        placed = [(px, py, lbl) for (px, py), lbl in zip(sorted(spots), labels)]
        target = next(lbl for px, py, lbl in placed if (px, py) == (x, y))
        swapped = next(lbl for px, py, lbl in placed if (px, py) == (y, x))
        svg = _coordinate_grid_svg(placed)
        stem = f"Which point is at ({x}, {y})?"
        ans_str = target
        distractors = []
        # Options stay in P–T order so the letters A–E do not scramble the point names.
        fixed_entries = [
            (lbl, None if lbl == target else "swapped_xy_coordinates" if lbl == swapped else "scale_interval_misread")
            for lbl in ["P", "Q", "R", "S", "T"]
        ]
        hints = [
            f"Start at (0, 0) and go {x} along the x-axis first.",
            rule,
            f"From x = {x}, count {y} straight up.",
        ]
        explanation = f"Going {x} along and {y} up lands on point {target}. Point {swapped} is at ({y}, {x}), with x and y swapped."
    elif difficulty == 1:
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
        h_dir = f"{abs(dx)} square{'s' if abs(dx) != 1 else ''} {'right' if dx > 0 else 'left'}"
        v_dir = f"{abs(dy)} square{'s' if abs(dy) != 1 else ''} {'up' if dy > 0 else 'down'}"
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

    if fixed_entries is not None:
        options, ans_id = build_fixed_mcq(fixed_entries)
    else:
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


def _pictogram_svg(title: str, labels: list[str], symbols: list[float], key_value: int) -> SvgBlock:
    row_h, x_label, x0, r = 30.0, 14.0, 76.0, 10.0
    height = 52 + row_h * len(labels) + 34
    elems = [
        f'<svg viewBox="0 0 300 {height:.0f}" xmlns="http://www.w3.org/2000/svg">',
        f'<rect x="2" y="2" width="296" height="{height - 4:.0f}" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>',
        f'<text x="150" y="22" text-anchor="middle" font-size="12" font-weight="700" fill="#1e293b">{title}</text>',
    ]
    for i, (lbl, count) in enumerate(zip(labels, symbols)):
        cy = 46 + i * row_h + row_h / 2
        elems.append(f'<text x="{x_label}" y="{cy + 4:.1f}" font-size="11" font-weight="600" fill="#1e293b">{lbl}</text>')
        whole = int(count)
        for j in range(whole):
            cx = x0 + j * 26
            elems.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="#fbbf24" stroke="#1e293b" stroke-width="1.5"/>')
        if count - whole:
            cx = x0 + whole * 26
            elems.append(
                f'<path d="M {cx:.1f} {cy - r:.1f} A {r} {r} 0 0 0 {cx:.1f} {cy + r:.1f} Z" '
                f'fill="#fbbf24" stroke="#1e293b" stroke-width="1.5"/>'
            )
    ky = height - 22
    elems.append(f'<circle cx="{x0:.1f}" cy="{ky:.1f}" r="{r}" fill="#fbbf24" stroke="#1e293b" stroke-width="1.5"/>')
    elems.append(f'<text x="{x0 + 18:.1f}" y="{ky + 4:.1f}" font-size="11" font-weight="700" fill="#1e293b">Key: one circle = {key_value}</text>')
    elems.append("</svg>")
    summary = ", ".join(f"{lbl} {c:g} circles" for lbl, c in zip(labels, symbols))
    return SvgBlock(
        view_box=f"0 0 300 {height:.0f}",
        markup="".join(elems),
        alt_text=f"Pictogram {title}. Key: one circle = {key_value}. {summary}",
    )


def _table_svg(title: str, headers: list[str], rows: list[list[str]]) -> SvgBlock:
    col_w = [70.0] + [88.0] * (len(headers) - 1)
    width = sum(col_w) + 24
    row_h = 24.0
    height = 36 + row_h * (len(rows) + 1) + 12
    elems = [
        f'<svg viewBox="0 0 {width:.0f} {height:.0f}" xmlns="http://www.w3.org/2000/svg">',
        f'<rect x="2" y="2" width="{width - 4:.0f}" height="{height - 4:.0f}" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>',
        f'<text x="{width / 2:.0f}" y="22" text-anchor="middle" font-size="12" font-weight="700" fill="#1e293b">{title}</text>',
    ]
    y0 = 34.0
    for ri, row in enumerate([headers, *rows]):
        x = 12.0
        y = y0 + ri * row_h
        for ci, cell in enumerate(row):
            fill = "#e0f2fe" if ri == 0 else "#ffffff"
            elems.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{col_w[ci]:.1f}" height="{row_h:.1f}" '
                f'fill="{fill}" stroke="#1e293b" stroke-width="1.2"/>'
            )
            weight = "700" if ri == 0 or ci == 0 else "500"
            elems.append(
                f'<text x="{x + col_w[ci] / 2:.1f}" y="{y + 16:.1f}" text-anchor="middle" font-size="11" '
                f'font-weight="{weight}" fill="#1e293b">{cell}</text>'
            )
            x += col_w[ci]
    elems.append("</svg>")
    summary = "; ".join(", ".join(f"{h} {c}" for h, c in zip(headers, row)) for row in rows)
    return SvgBlock(
        view_box=f"0 0 {width:.0f} {height:.0f}",
        markup="".join(elems),
        alt_text=f"Table {title}: {summary}",
    )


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

    if difficulty == 1 and rng.random() < 0.5:
        key_value = rng.choice([2, 4, 10])
        symbols = [rng.randint(1, 6) + rng.choice([0, 0.5]) for _ in labels]
        idx = rng.randint(0, 3)
        whole = int(symbols[idx])
        has_half = symbols[idx] != whole
        ans = int(symbols[idx] * key_value)
        svg = _pictogram_svg(title, labels, symbols, key_value)
        stem = f"Look at the pictogram '{title}'. What number does it show for {labels[idx]}?"
        unit = None
        hints = [
            f"Check the key first: one whole circle stands for {key_value}.",
            f"A half circle stands for half of {key_value}, which is {key_value // 2}.",
            f"{labels[idx]} has {whole} whole circle{'s' if whole != 1 else ''}"
            f"{' and a half circle' if has_half else ''}.",
        ]
        explanation = (
            f"{whole} × {key_value} = {whole * key_value}"
            + (f", plus {key_value // 2} for the half circle, makes {ans}." if has_half else ".")
        )
    elif difficulty == 1:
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
    elif difficulty == 2 and rng.random() < 0.4:
        days = ["Mon", "Tue", "Wed", "Thu", "Fri"]
        day_names = dict(zip(days, ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]))
        cols = rng.choice([("Fiction", "Non-fiction"), ("Boys", "Girls"), ("Morning", "Afternoon")])
        tbl_title = {"Fiction": "Library Books Borrowed", "Boys": "Children at Football Club", "Morning": "Visitors to the Museum"}[cols[0]]
        data = [[rng.randint(8, 48), rng.randint(8, 48)] for _ in days]
        svg = _table_svg(tbl_title, ["Day", *cols], [[d, str(a), str(b)] for d, (a, b) in zip(days, data)])
        unit = None
        task = rng.choice(["day_total", "col_diff", "two_day_total"])
        if task == "day_total":
            di = rng.randrange(len(days))
            ans = sum(data[di])
            stem = f"Use the table '{tbl_title}'. How many were there altogether on {day_names[days[di]]}?"
            hints = [
                f"Find the row for {days[di]}.",
                f"Add the {cols[0]} and {cols[1]} numbers in that row.",
                f"{data[di][0]} + {data[di][1]} = ?",
            ]
            explanation = f"On {days[di]}: {data[di][0]} + {data[di][1]} = {ans}."
        elif task == "col_diff":
            di = rng.randrange(len(days))
            if data[di][0] == data[di][1]:
                data[di][1] += 3
                svg = _table_svg(tbl_title, ["Day", *cols], [[d, str(a), str(b)] for d, (a, b) in zip(days, data)])
            hi_c = 0 if data[di][0] > data[di][1] else 1
            ans = abs(data[di][0] - data[di][1])
            stem = (
                f"Use the table '{tbl_title}'. On {day_names[days[di]]}, how many more were in the "
                f"{cols[hi_c]} column than the {cols[1 - hi_c]} column?"
            )
            hints = [
                f"Find the row for {days[di]}.",
                "Subtract the smaller number from the larger number.",
                f"{max(data[di])} − {min(data[di])} = ?",
            ]
            explanation = f"On {days[di]}: {max(data[di])} − {min(data[di])} = {ans}."
        else:
            ci = rng.randrange(2)
            d1, d2 = sorted(rng.sample(range(len(days)), 2))
            ans = data[d1][ci] + data[d2][ci]
            stem = (
                f"Use the table '{tbl_title}'. What is the {cols[ci]} total for "
                f"{day_names[days[d1]]} and {day_names[days[d2]]} together?"
            )
            hints = [
                f"Look down the {cols[ci]} column only.",
                f"Read the numbers for {days[d1]} and {days[d2]}.",
                f"{data[d1][ci]} + {data[d2][ci]} = ?",
            ]
            explanation = f"{cols[ci]}: {days[d1]} {data[d1][ci]} + {days[d2]} {data[d2][ci]} = {ans}."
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
