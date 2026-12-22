import random
from typing import Any

from app.generators.base import deterministic_id, register_generator, validate_question
from app.generators.nvr.state import (
    DOT_CORNERS,
    FILL_KINDS,
    ROTATABLE_SHAPES,
    ROTATIONS,
    SHAPE_KINDS,
    ShapeState,
)
from app.generators.nvr.svg_render import render_shape_svg
from app.generators.nvr.transforms import (
    cycle_count,
    cycle_fill,
    cycle_shape,
    invert_fill,
    orbit_dot_ccw,
    orbit_dot_cw,
    rotate_ccw,
    rotate_cw,
    toggle_scale,
)
from app.schemas.question import MatrixBlock, MatrixCell, Option, Question, TextBlock


def _build_svg_options(
    rng: random.Random,
    qid: str,
    correct: ShapeState,
    distractors: list[tuple[ShapeState, str]],
    count: int = 5,
) -> tuple[list[Option], str, list[str]]:
    """Build strictly visually unique SVG options using visual_canonical_key()."""
    seen_keys = {correct.visual_canonical_key()}
    picked: list[tuple[ShapeState, str | None]] = [(correct, None)]
    for st, tag in distractors:
        key = st.visual_canonical_key()
        if key not in seen_keys:
            seen_keys.add(key)
            picked.append((st, tag))
        if len(picked) == count:
            break

    # Safety fallback mutations if needed to always reach 5 visually distinct options
    fallback_mutations = [
        lambda s: cycle_fill(s, 1),
        lambda s: cycle_fill(s, 2),
        lambda s: cycle_count(s, 1),
        lambda s: cycle_shape(s, 1),
        lambda s: cycle_shape(s, 2),
        lambda s: orbit_dot_cw(s, 1),
        lambda s: toggle_scale(s),
    ]
    for fn in fallback_mutations:
        if len(picked) == count:
            break
        cand = fn(correct)
        key = cand.visual_canonical_key()
        if key not in seen_keys:
            seen_keys.add(key)
            picked.append((cand, "wrong_shape_kind"))

    rng.shuffle(picked)
    labels = ["A", "B", "C", "D", "E"][:count]
    options: list[Option] = []
    answer_id = ""
    visual_keys: list[str] = []
    short_qid = qid.split("-")[0]
    for opt_id, (st, tag) in zip(labels, picked):
        svg = render_shape_svg(st, f"{short_qid}-opt-{opt_id}")
        options.append(Option(id=opt_id, content=svg, distractor_tag=tag))
        visual_keys.append(repr(st.visual_canonical_key()))
        if tag is None:
            answer_id = opt_id
    return options, answer_id, visual_keys


@register_generator("nvr.series_single")
def gen_nvr_series_single(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "nvr.series_single"
    qid = deterministic_id(skill_id, difficulty, seed)
    short_qid = qid.split("-")[0]
    rule = "Check one visual feature at a time—shape, rotation, shading, count, or dot corner—to see how each box changes step by step."

    if difficulty == 1:
        rule_type = rng.choice(["rotate_cw", "fill_cycle", "count_inc", "dot_cw"])
        if rule_type == "rotate_cw":
            base = ShapeState(
                kind=rng.choice(ROTATABLE_SHAPES),
                rotation_deg=rng.choice(ROTATIONS),
                fill=rng.choice(FILL_KINDS),
                count=1,
            )
            step_fn = lambda s: rotate_cw(s, 1)
            desc = "the shape turns 90° clockwise each step"
            distractors = [
                (rotate_ccw(base, 1), "wrong_rotation_direction"),
                (rotate_cw(base, 2), "wrong_rotation_angle"),
                (base, "wrong_rotation_angle"),
                (cycle_fill(rotate_cw(base, 3), 1), "wrong_fill_pattern"),
                (rotate_cw(cycle_shape(base, 1), 3), "wrong_shape_kind"),
            ]
        elif rule_type == "fill_cycle":
            f1, f2 = rng.sample(list(FILL_KINDS), 2)
            other_fills = [f for f in FILL_KINDS if f not in (f1, f2)]
            base = ShapeState(
                kind=rng.choice(SHAPE_KINDS),
                rotation_deg=0,
                fill=f1,
                count=1,
            )
            step_fn = lambda s, a=f1, b=f2: s.with_changes(fill=b if s.fill == a else a)
            desc = f"the shading alternates between {f1} and {f2} ({f1} → {f2} → {f1} → {f2})"
            target_tmp = step_fn(step_fn(step_fn(base)))
            distractors = [
                (target_tmp.with_changes(fill=f1), "wrong_fill_pattern"),
                (target_tmp.with_changes(fill=other_fills[0]), "wrong_fill_pattern"),
                (target_tmp.with_changes(fill=other_fills[1]), "wrong_fill_pattern"),
                (cycle_shape(target_tmp, 1), "wrong_shape_kind"),
                (cycle_count(target_tmp, 1), "wrong_shape_count"),
            ]
        elif rule_type == "count_inc":
            base = ShapeState(
                kind=rng.choice(SHAPE_KINDS),
                rotation_deg=0,
                fill=rng.choice(FILL_KINDS),
                count=1,
            )
            step_fn = lambda s: cycle_count(s, 1)
            desc = "one extra shape is added in each box (1 → 2 → 3 → 4)"
            target_tmp = step_fn(step_fn(step_fn(base)))
            distractors = [
                (target_tmp.with_changes(count=3), "wrong_shape_count"),
                (target_tmp.with_changes(count=2), "wrong_shape_count"),
                (target_tmp.with_changes(count=1), "wrong_shape_count"),
                (cycle_fill(target_tmp, 1), "wrong_fill_pattern"),
                (cycle_shape(target_tmp, 1), "wrong_shape_kind"),
            ]
        else:
            base = ShapeState(
                kind=rng.choice(SHAPE_KINDS),
                rotation_deg=0,
                fill=rng.choice(FILL_KINDS),
                count=1,
                inner_dot=rng.choice(DOT_CORNERS),
            )
            step_fn = lambda s: orbit_dot_cw(s, 1)
            desc = "the corner dot moves one corner clockwise each step"
            target_tmp = step_fn(step_fn(step_fn(base)))
            distractors = [
                (orbit_dot_ccw(target_tmp, 1), "wrong_dot_corner"),
                (orbit_dot_cw(target_tmp, 1), "wrong_dot_corner"),
                (orbit_dot_cw(target_tmp, 2), "wrong_dot_corner"),
                (cycle_fill(target_tmp, 1), "wrong_fill_pattern"),
                (target_tmp.with_changes(inner_dot="none"), "wrong_dot_corner"),
            ]
    elif difficulty == 2:
        rule_type = rng.choice(["rotate_ccw", "dot_ccw", "rot_and_fill"])
        if rule_type == "rotate_ccw":
            base = ShapeState(
                kind=rng.choice(ROTATABLE_SHAPES),
                rotation_deg=rng.choice(ROTATIONS),
                fill=rng.choice(FILL_KINDS),
                count=1,
                inner_dot=rng.choice(DOT_CORNERS),
            )
            step_fn = lambda s: rotate_ccw(s, 1)
            desc = "the shape turns 90° anticlockwise each step while the corner dot stays still"
            target_tmp = step_fn(step_fn(step_fn(base)))
            distractors = [
                (rotate_cw(step_fn(step_fn(base)), 1), "wrong_rotation_direction"),
                (rotate_ccw(target_tmp, 1), "wrong_rotation_angle"),
                (orbit_dot_cw(target_tmp, 1), "wrong_dot_corner"),
                (cycle_fill(target_tmp, 1), "wrong_fill_pattern"),
                (rotate_cw(base, 2), "wrong_rotation_angle"),
            ]
        elif rule_type == "dot_ccw":
            base = ShapeState(
                kind=rng.choice(SHAPE_KINDS),
                rotation_deg=0,
                fill=rng.choice(FILL_KINDS),
                count=rng.choice([1, 2]),
                inner_dot=rng.choice(DOT_CORNERS),
            )
            step_fn = lambda s: orbit_dot_ccw(s, 1)
            desc = "the corner dot moves one corner anticlockwise each step"
            target_tmp = step_fn(step_fn(step_fn(base)))
            distractors = [
                (orbit_dot_cw(target_tmp, 1), "wrong_dot_corner"),
                (orbit_dot_ccw(target_tmp, 1), "wrong_dot_corner"),
                (orbit_dot_cw(target_tmp, 2), "wrong_dot_corner"),
                (cycle_fill(target_tmp, 1), "wrong_fill_pattern"),
                (cycle_count(target_tmp, 1), "wrong_shape_count"),
            ]
        else:
            f1, f2 = rng.sample(list(FILL_KINDS), 2)
            other_fills = [f for f in FILL_KINDS if f not in (f1, f2)]
            base = ShapeState(
                kind=rng.choice(ROTATABLE_SHAPES),
                rotation_deg=rng.choice(ROTATIONS),
                fill=f1,
                count=1,
            )
            alt_fill = lambda s, a=f1, b=f2: s.with_changes(fill=b if s.fill == a else a)
            step_fn = lambda s: alt_fill(rotate_cw(s, 1))
            desc = f"the shape rotates 90° clockwise AND the shading alternates between {f1} and {f2}"
            s2 = step_fn(step_fn(base))
            target_tmp = step_fn(s2)
            distractors = [
                (rotate_cw(s2, 1), "partial_rule_match"),
                (alt_fill(s2), "partial_rule_match"),
                (alt_fill(rotate_ccw(s2, 1)), "wrong_rotation_direction"),
                (target_tmp.with_changes(fill=other_fills[0]), "wrong_fill_pattern"),
                (cycle_shape(target_tmp, 1), "wrong_shape_kind"),
            ]
    else:
        # L3 Stretch: 2 simultaneous rules (rotation + dot orbit OR count + fill)
        if rng.random() < 0.5:
            base = ShapeState(
                kind=rng.choice(ROTATABLE_SHAPES),
                rotation_deg=rng.choice(ROTATIONS),
                fill=rng.choice(FILL_KINDS),
                count=1,
                inner_dot=rng.choice(DOT_CORNERS),
            )
            step_fn = lambda s: orbit_dot_cw(rotate_cw(s, 1), 1)
            desc = "the shape turns 90° clockwise AND the corner dot moves one corner clockwise"
            s2 = step_fn(step_fn(base))
            target_tmp = step_fn(s2)
            distractors = [
                (rotate_cw(s2, 1), "partial_rule_match"),
                (orbit_dot_cw(s2, 1), "partial_rule_match"),
                (orbit_dot_ccw(rotate_cw(s2, 1), 1), "wrong_dot_corner"),
                (orbit_dot_cw(rotate_ccw(s2, 1), 1), "wrong_rotation_direction"),
                (cycle_fill(target_tmp, 1), "wrong_fill_pattern"),
            ]
        else:
            f1, f2 = rng.sample(list(FILL_KINDS), 2)
            other_fills = [f for f in FILL_KINDS if f not in (f1, f2)]
            base = ShapeState(
                kind=rng.choice(SHAPE_KINDS),
                rotation_deg=0,
                fill=f1,
                count=1,
            )
            alt_fill = lambda s, a=f1, b=f2: s.with_changes(fill=b if s.fill == a else a)
            step_fn = lambda s: alt_fill(cycle_count(s, 1))
            desc = f"one extra shape is added each box (1 → 2 → 3 → 4) AND the shading alternates between {f1} and {f2}"
            s2 = step_fn(step_fn(base))
            target_tmp = step_fn(s2)
            distractors = [
                (cycle_count(s2, 1), "partial_rule_match"),
                (alt_fill(s2), "partial_rule_match"),
                (target_tmp.with_changes(fill=other_fills[0]), "wrong_fill_pattern"),
                (target_tmp.with_changes(count=2), "wrong_shape_count"),
                (cycle_shape(target_tmp, 1), "wrong_shape_kind"),
            ]

    seq = [base]
    for _ in range(3):
        seq.append(step_fn(seq[-1]))
    shown, answer_state = seq[:3], seq[3]

    cells = [
        MatrixCell(row=0, col=i, content=render_shape_svg(st, f"{short_qid}-cell-{i}"))
        for i, st in enumerate(shown)
    ]
    cells.append(MatrixCell(row=0, col=3, content=None))

    options, ans_id, visual_keys = _build_svg_options(rng, qid, answer_state, distractors, count=5)
    stem = "Which figure completes the pattern series?"
    hints = [
        "Compare Box 1 to Box 2, then Box 2 to Box 3—spot what changes and what stays the same.",
        rule,
        f"In this series, {desc}.",
    ]
    explanation = f"Moving from left to right, {desc}, which leads to Option {ans_id}."

    q = Question(
        id=qid,
        skill_id=skill_id,
        subject="nvr",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=stem), MatrixBlock(rows=1, cols=4, cells=cells)],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
        metadata={"option_visual_keys": visual_keys},
    )
    validate_question(q)
    return q


@register_generator("nvr.odd_one_out")
def gen_nvr_odd_one_out(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "nvr.odd_one_out"
    qid = deterministic_id(skill_id, difficulty, seed)
    rule = "Compare all five figures using shape, shading, count, size, and dot position—four share the same exact rule while one breaks it."

    if difficulty == 1:
        # 4 share the same fill (varying shapes), 1 has a different fill
        shared_fill = rng.choice(FILL_KINDS)
        other_fill = rng.choice([f for f in FILL_KINDS if f != shared_fill])
        kinds = rng.sample(list(SHAPE_KINDS), 5)
        normal = [ShapeState(kind=k, fill=shared_fill, count=1) for k in kinds[:4]]
        outlier = ShapeState(kind=kinds[4], fill=other_fill, count=1)
        tag = "wrong_fill_pattern"
        desc = f"four figures have '{shared_fill}' shading while the odd one out has '{other_fill}' shading"
    elif difficulty == 2:
        variant = rng.choice(["count", "dot"])
        if variant == "count":
            shared_count = rng.choice([2, 3, 4])
            other_count = rng.choice([c for c in [1, 2, 3, 4] if c != shared_count])
            kinds = rng.sample(list(SHAPE_KINDS), 5)
            fills = [rng.choice(FILL_KINDS) for _ in range(5)]
            normal = [ShapeState(kind=kinds[i], fill=fills[i], count=shared_count) for i in range(4)]
            outlier = ShapeState(kind=kinds[4], fill=fills[4], count=other_count)
            tag = "wrong_shape_count"
            desc = f"four boxes contain {shared_count} shapes while the odd one out contains {other_count}"
        else:
            shared_dot = rng.choice(DOT_CORNERS)
            other_dot = rng.choice([d for d in DOT_CORNERS if d != shared_dot])
            kinds = rng.sample(list(SHAPE_KINDS), 5)
            fills = [rng.choice(FILL_KINDS) for _ in range(5)]
            normal = [ShapeState(kind=kinds[i], fill=fills[i], inner_dot=shared_dot) for i in range(4)]
            outlier = ShapeState(kind=kinds[4], fill=fills[4], inner_dot=other_dot)
            tag = "wrong_dot_corner"
            desc = f"four boxes have the dot in the {shared_dot.replace('_', ' ')} corner while one is in the {other_dot.replace('_', ' ')}"
    else:
        # L3: 4 are rotated versions of the same chiral L-shape; 1 is mirror-flipped!
        fill = rng.choice(FILL_KINDS)
        rots = list(ROTATIONS)
        rng.shuffle(rots)
        normal = [ShapeState(kind="l_shape", rotation_deg=r, fill=fill, flipped_x=False) for r in rots]
        outlier = ShapeState(kind="l_shape", rotation_deg=rng.choice(ROTATIONS), fill=fill, flipped_x=True)
        tag = "mirror_flip_decoy"
        desc = "four L-shapes are simple rotations of one another, while the odd one out has been mirror-flipped"

    distractors = [(st, tag) for st in normal]
    options, ans_id, visual_keys = _build_svg_options(rng, qid, outlier, distractors, count=5)

    stem = "Four of these figures follow the same visual rule. Which ONE is the odd one out?"
    hints = [
        "Check one property at a time across all five options: shape, shading, count, dot corner, and handedness.",
        rule,
        f"Look closely: {desc}.",
    ]
    explanation = f"Option {ans_id} is the odd one out because {desc}."

    q = Question(
        id=qid,
        skill_id=skill_id,
        subject="nvr",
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
        metadata={"option_visual_keys": visual_keys},
    )
    validate_question(q)
    return q


@register_generator("nvr.matrix_2x2")
def gen_nvr_matrix_2x2(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "nvr.matrix_2x2"
    qid = deterministic_id(skill_id, difficulty, seed)
    short_qid = qid.split("-")[0]
    rule = "Find what changes moving across the top row, then apply the exact same change across the bottom row (and check down the columns too)."

    k1, k2 = rng.sample(list(ROTATABLE_SHAPES), 2)
    f1, f2 = rng.sample(list(FILL_KINDS), 2)

    if difficulty == 1:
        # Row rule: change fill (same f1 -> f2 across both rows) OR rotate 90 CW; Column rule: change shape
        if rng.random() < 0.5:
            tl = ShapeState(kind=k1, rotation_deg=0, fill=f1)
            tr = tl.with_changes(fill=f2)
            bl = ShapeState(kind=k2, rotation_deg=0, fill=f1)
            br = bl.with_changes(fill=f2)
            desc = f"moving across each row changes the shading from {f1} to {f2}, while the shape stays the same across each row"
            distractors = [
                (bl, "wrong_fill_pattern"),
                (tr, "wrong_shape_kind"),
                (cycle_fill(br, 1), "wrong_fill_pattern"),
                (rotate_cw(br, 1), "wrong_rotation_angle"),
                (cycle_count(br, 1), "wrong_shape_count"),
            ]
        else:
            r0 = rng.choice(ROTATIONS)
            tl = ShapeState(kind=k1, rotation_deg=r0, fill=f1)
            tr = rotate_cw(tl, 1)
            bl = ShapeState(kind=k2, rotation_deg=r0, fill=f1)
            br = rotate_cw(bl, 1)
            desc = "moving across each row turns the shape 90° clockwise"
            distractors = [
                (rotate_ccw(bl, 1), "wrong_rotation_direction"),
                (bl, "wrong_rotation_angle"),
                (rotate_cw(bl, 2), "wrong_rotation_angle"),
                (tr, "wrong_shape_kind"),
                (invert_fill(br), "wrong_fill_pattern"),
            ]
    elif difficulty == 2:
        # Row rule: rotate 90 CW + unambiguous shading rule (either empty <-> solid inversion, or same f1 -> f2)
        r0 = rng.choice(ROTATIONS)
        if rng.random() < 0.5:
            # Binary white <-> black inversion (empty <-> solid)
            row1_fill, row2_fill = rng.sample(["empty", "solid"], 2)
            tl = ShapeState(kind=k1, rotation_deg=r0, fill=row1_fill)
            tr = invert_fill(rotate_cw(tl, 1))
            bl = ShapeState(kind=k2, rotation_deg=r0, fill=row2_fill)
            br = invert_fill(rotate_cw(bl, 1))
            desc = "moving across each row rotates the shape 90° clockwise AND flips solid ↔ empty shading"
        else:
            # Identical f1 -> f2 fill change in both rows
            tl = ShapeState(kind=k1, rotation_deg=r0, fill=f1)
            tr = rotate_cw(tl, 1).with_changes(fill=f2)
            bl = ShapeState(kind=k2, rotation_deg=r0, fill=f1)
            br = rotate_cw(bl, 1).with_changes(fill=f2)
            desc = f"moving across each row rotates the shape 90° clockwise AND changes shading from {f1} to {f2}"
        distractors = [
            (rotate_cw(bl, 1), "partial_rule_match"),
            (bl.with_changes(fill=br.fill), "partial_rule_match"),
            (rotate_ccw(bl, 1).with_changes(fill=br.fill), "wrong_rotation_direction"),
            (tr, "wrong_shape_kind"),
            (rotate_cw(bl, 2).with_changes(fill=br.fill), "wrong_rotation_angle"),
        ]
    else:
        # L3: Row rule = rotate 90 CW + orbit dot CW; Column rule = count +1 & new shape
        r0 = rng.choice(ROTATIONS)
        d0 = rng.choice(DOT_CORNERS)
        tl = ShapeState(kind=k1, rotation_deg=r0, fill=f1, count=1, inner_dot=d0)
        tr = orbit_dot_cw(rotate_cw(tl, 1), 1)
        bl = ShapeState(kind=k2, rotation_deg=r0, fill=f2, count=2, inner_dot=d0)
        br = orbit_dot_cw(rotate_cw(bl, 1), 1)
        desc = "moving across each row rotates the shapes 90° clockwise AND moves the corner dot one corner clockwise"
        distractors = [
            (rotate_cw(bl, 1), "partial_rule_match"),
            (orbit_dot_cw(bl, 1), "partial_rule_match"),
            (orbit_dot_ccw(rotate_cw(bl, 1), 1), "wrong_dot_corner"),
            (orbit_dot_cw(rotate_ccw(bl, 1), 1), "wrong_rotation_direction"),
            (br.with_changes(count=1), "wrong_shape_count"),
        ]

    cells = [
        MatrixCell(row=0, col=0, content=render_shape_svg(tl, f"{short_qid}-00")),
        MatrixCell(row=0, col=1, content=render_shape_svg(tr, f"{short_qid}-01")),
        MatrixCell(row=1, col=0, content=render_shape_svg(bl, f"{short_qid}-10")),
        MatrixCell(row=1, col=1, content=None),
    ]
    options, ans_id, visual_keys = _build_svg_options(rng, qid, br, distractors, count=5)

    stem = "Which figure completes the 2×2 matrix?"
    hints = [
        "Compare the top-left box to the top-right box first.",
        rule,
        f"Here, {desc}. Apply that exact rule to the bottom-left box.",
    ]
    explanation = f"In this 2×2 matrix, {desc}, giving Option {ans_id}."

    q = Question(
        id=qid,
        skill_id=skill_id,
        subject="nvr",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=stem), MatrixBlock(rows=2, cols=2, cells=cells)],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
        metadata={"option_visual_keys": visual_keys},
    )
    validate_question(q)
    return q


@register_generator("nvr.analogies")
def gen_nvr_analogies(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "nvr.analogies"
    qid = deterministic_id(skill_id, difficulty, seed)
    short_qid = qid.split("-")[0]
    rule = "Work out every change that turns shape A into shape B, then apply those exact same changes to shape C."

    k1, k2 = rng.sample(list(ROTATABLE_SHAPES), 2)
    f1, f2 = rng.sample(list(FILL_KINDS), 2)
    r1 = rng.choice(ROTATIONS)
    r2 = rng.choice(ROTATIONS)

    if difficulty == 1:
        if rng.random() < 0.5:
            # Unambiguous fill rule: either binary white <-> black inversion (both empty/solid),
            # or identical start -> end shading (both start with f1 and change to f2).
            if rng.random() < 0.5:
                fa, fc = rng.sample(["empty", "solid"], 2)
                a = ShapeState(kind=k1, rotation_deg=r1, fill=fa, count=1)
                c = ShapeState(kind=k2, rotation_deg=r2, fill=fc, count=1)
                b, d = invert_fill(a), invert_fill(c)
                desc = "flips solid ↔ empty shading (white becomes black, black becomes white)"
            else:
                a = ShapeState(kind=k1, rotation_deg=r1, fill=f1, count=1)
                c = ShapeState(kind=k2, rotation_deg=r2, fill=f1, count=1)
                b, d = a.with_changes(fill=f2), c.with_changes(fill=f2)
                desc = f"changes the shading from {f1} to {f2}"
            distractors = [
                (c, "wrong_fill_pattern"),
                (cycle_fill(d, 1), "wrong_fill_pattern"),
                (cycle_fill(d, 2), "wrong_fill_pattern"),
                (rotate_cw(d, 1), "wrong_rotation_angle"),
                (b, "wrong_shape_kind"),
                (cycle_count(d, 1), "wrong_shape_count"),
            ]
        else:
            a = ShapeState(kind=k1, rotation_deg=r1, fill=f1, count=1)
            c = ShapeState(kind=k2, rotation_deg=r2, fill=f2, count=1)
            # 90° CW is never visually identical to a horizontal/vertical reflection for any
            # shape in ROTATABLE_SHAPES (unlike a 180° turn on symmetric triangles or arrows).
            b, d = rotate_cw(a, 1), rotate_cw(c, 1)
            desc = "rotates the shape 90° clockwise (a quarter turn)"
            distractors = [
                (rotate_ccw(c, 1), "wrong_rotation_direction"),
                (rotate_cw(c, 2), "wrong_rotation_angle"),
                (c, "wrong_rotation_angle"),
                (invert_fill(d), "wrong_fill_pattern"),
                (b, "wrong_shape_kind"),
            ]
    elif difficulty == 2:
        if rng.random() < 0.5:
            fa, fc = rng.sample(["empty", "solid"], 2)
            a = ShapeState(kind=k1, rotation_deg=r1, fill=fa, count=1, scale=1.0)
            c = ShapeState(kind=k2, rotation_deg=r2, fill=fc, count=1, scale=1.0)
            b, d = invert_fill(cycle_count(a, 1)), invert_fill(cycle_count(c, 1))
            desc = "adds one extra shape AND flips solid ↔ empty shading"
        else:
            a = ShapeState(kind=k1, rotation_deg=r1, fill=f1, count=1, scale=1.0)
            c = ShapeState(kind=k2, rotation_deg=r2, fill=f1, count=1, scale=1.0)
            b = cycle_count(a, 1).with_changes(fill=f2)
            d = cycle_count(c, 1).with_changes(fill=f2)
            desc = f"adds one extra shape AND changes the shading from {f1} to {f2}"
        distractors = [
            (cycle_count(c, 1), "partial_rule_match"),
            (c.with_changes(fill=d.fill), "partial_rule_match"),
            (cycle_count(c, 2).with_changes(fill=d.fill), "wrong_shape_count"),
            (cycle_fill(d, 1), "wrong_fill_pattern"),
            (b, "wrong_shape_kind"),
        ]
    else:
        d_corner = rng.choice(DOT_CORNERS)
        fa, fc = rng.sample(["empty", "solid"], 2)
        a = ShapeState(kind=k1, rotation_deg=r1, fill=fa, count=1, inner_dot=d_corner)
        c = ShapeState(kind=k2, rotation_deg=r2, fill=fc, count=1, inner_dot=orbit_dot_cw(a, 1).inner_dot)
        tx = lambda s: invert_fill(orbit_dot_cw(rotate_cw(s, 1), 2))
        desc = "rotates the shape 90° clockwise, flips solid ↔ empty shading, AND moves the dot to the opposite corner"
        b, d = tx(a), tx(c)
        distractors = [
            (invert_fill(rotate_cw(c, 1)), "partial_rule_match"),
            (orbit_dot_cw(rotate_cw(c, 1), 2), "partial_rule_match"),
            (invert_fill(orbit_dot_cw(rotate_ccw(c, 1), 2)), "wrong_rotation_direction"),
            (invert_fill(orbit_dot_cw(rotate_cw(c, 1), 1)), "wrong_dot_corner"),
            (toggle_scale(d), "wrong_shape_kind"),
        ]

    cells = [
        MatrixCell(row=0, col=0, content=render_shape_svg(a, f"{short_qid}-A")),
        MatrixCell(row=0, col=1, content=TextBlock(content="→")),
        MatrixCell(row=0, col=2, content=render_shape_svg(b, f"{short_qid}-B")),
        MatrixCell(row=1, col=0, content=render_shape_svg(c, f"{short_qid}-C")),
        MatrixCell(row=1, col=1, content=TextBlock(content="→")),
        MatrixCell(row=1, col=2, content=None),
    ]
    options, ans_id, visual_keys = _build_svg_options(rng, qid, d, distractors, count=5)

    stem = "The first shape transforms into the second shape. Apply the exact same transformation to the third shape."
    hints = [
        "List everything that changes between the top-left shape and the top-right shape.",
        rule,
        f"The transformation {desc}.",
    ]
    explanation = f"The analogy rule {desc}. Applying that to the bottom-left figure gives Option {ans_id}."

    q = Question(
        id=qid,
        skill_id=skill_id,
        subject="nvr",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=stem), MatrixBlock(rows=2, cols=3, cells=cells)],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
        metadata={"option_visual_keys": visual_keys},
    )
    validate_question(q)
    return q

