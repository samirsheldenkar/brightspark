import random
from typing import Any

from app.generators.base import deterministic_id, register_generator, validate_question
from app.generators.nvr.svg_render import render_chiral_grid_svg
from app.schemas.question import Option, Question, TextBlock

# Chiral 4x4 tile motifs: each motif has NO rotational or reflectional symmetries
# (all 8 transforms in dihedral group D4 produce strictly distinct grids!).
_CHIRAL_MOTIFS: list[tuple[list[tuple[int, int, str]], tuple[int, int]]] = [
    # Flag-L motif
    ([(0, 0, "solid"), (1, 0, "solid"), (2, 0, "solid"), (2, 1, "striped"), (0, 1, "striped"), (0, 2, "solid")], (0, 2)),
    # Stair-hook motif
    ([(0, 1, "solid"), (1, 1, "striped"), (2, 1, "solid"), (2, 2, "solid"), (2, 3, "striped"), (1, 0, "solid")], (1, 0)),
    # Asymmetric J-bar motif
    ([(0, 0, "striped"), (0, 1, "solid"), (1, 1, "solid"), (2, 1, "striped"), (3, 1, "solid"), (3, 2, "solid")], (0, 0)),
    # P-flag motif
    ([(0, 0, "solid"), (1, 0, "striped"), (2, 0, "solid"), (3, 0, "solid"), (0, 1, "solid"), (1, 2, "striped")], (1, 2)),
    # Lightning-step motif
    ([(0, 0, "solid"), (0, 1, "striped"), (1, 1, "solid"), (1, 2, "solid"), (2, 2, "striped"), (2, 3, "solid")], (0, 0)),
    # Asymmetric T-wing motif
    ([(0, 1, "striped"), (1, 0, "solid"), (1, 1, "solid"), (1, 2, "striped"), (1, 3, "solid"), (2, 1, "solid")], (0, 1)),
    # Corner-bracket motif
    ([(0, 0, "solid"), (0, 1, "solid"), (0, 2, "striped"), (1, 0, "striped"), (2, 0, "solid"), (2, 1, "solid")], (0, 2)),
    # Twin-foot motif
    ([(0, 1, "solid"), (1, 1, "solid"), (2, 1, "striped"), (2, 2, "solid"), (3, 0, "striped"), (3, 1, "solid")], (3, 0)),
]


def _rot90_cw(r: int, c: int) -> tuple[int, int]:
    return (c, 3 - r)


def _flip_h(r: int, c: int) -> tuple[int, int]:
    return (r, 3 - c)


def _flip_v(r: int, c: int) -> tuple[int, int]:
    return (3 - r, c)


def _apply_motif_transform(
    cells: list[tuple[int, int, str]],
    marker: tuple[int, int],
    rot_steps: int = 0,
    flip_horizontal: bool = False,
    flip_vertical: bool = False,
) -> tuple[list[tuple[int, int, str]], tuple[int, int]]:
    def tx(r: int, c: int) -> tuple[int, int]:
        nr, nc = r, c
        for _ in range(rot_steps % 4):
            nr, nc = _rot90_cw(nr, nc)
        if flip_horizontal:
            nr, nc = _flip_h(nr, nc)
        if flip_vertical:
            nr, nc = _flip_v(nr, nc)
        return nr, nc

    new_cells = [(tx(r, c)[0], tx(r, c)[1], f) for r, c, f in cells]
    new_marker = tx(*marker)
    return new_cells, new_marker


def _motif_key(cells: list[tuple[int, int, str]], marker: tuple[int, int]) -> str:
    return repr((tuple(sorted(cells)), marker))


def _build_motif_options(
    rng: random.Random,
    qid: str,
    correct: tuple[list[tuple[int, int, str]], tuple[int, int]],
    distractors: list[tuple[tuple[list[tuple[int, int, str]], tuple[int, int]], str]],
) -> tuple[list[Option], str, list[str]]:
    seen = {_motif_key(*correct)}
    picked: list[tuple[tuple[list[tuple[int, int, str]], tuple[int, int]], str | None]] = [(correct, None)]
    for motif, tag in distractors:
        key = _motif_key(*motif)
        if key not in seen:
            seen.add(key)
            picked.append((motif, tag))
        if len(picked) == 5:
            break
    if len(picked) < 5:
        raise ValueError("Spatial motif generator failed to construct 5 distinct options")

    rng.shuffle(picked)
    labels = ["A", "B", "C", "D", "E"]
    short_qid = qid.split("-")[0]
    options: list[Option] = []
    answer_id = ""
    visual_keys: list[str] = []
    for opt_id, (motif, tag) in zip(labels, picked):
        svg = render_chiral_grid_svg(motif[0], motif[1], f"{short_qid}-opt-{opt_id}")
        options.append(Option(id=opt_id, content=svg, distractor_tag=tag))
        visual_keys.append(_motif_key(*motif))
        if tag is None:
            answer_id = opt_id
    return options, answer_id, visual_keys


@register_generator("nvr.spatial_reflection")
def gen_spatial_reflection(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "nvr.spatial_reflection"
    qid = deterministic_id(skill_id, difficulty, seed)
    short_qid = qid.split("-")[0]
    rule = "Parts closest to the dotted mirror line stay closest to the mirror line on the other side, just flipped over like a reflection."

    base_cells, base_marker = rng.choice(_CHIRAL_MOTIFS)
    pre_rot = rng.choice([0, 1, 2, 3]) if difficulty >= 2 else 0
    src_cells, src_marker = _apply_motif_transform(base_cells, base_marker, rot_steps=pre_rot)

    axis = "vertical" if difficulty == 1 else rng.choice(["vertical", "horizontal"])
    if axis == "vertical":
        ans_motif = _apply_motif_transform(src_cells, src_marker, flip_horizontal=True)
        wrong_axis = _apply_motif_transform(src_cells, src_marker, flip_vertical=True)
        axis_desc = "vertical blue dotted mirror line on the right"
    else:
        ans_motif = _apply_motif_transform(src_cells, src_marker, flip_vertical=True)
        wrong_axis = _apply_motif_transform(src_cells, src_marker, flip_horizontal=True)
        axis_desc = "horizontal blue dotted mirror line at the bottom"

    distractors = [
        (wrong_axis, "wrong_mirror_axis"),
        (_apply_motif_transform(src_cells, src_marker, rot_steps=2), "rotation_instead_of_reflection"),
        (_apply_motif_transform(src_cells, src_marker, rot_steps=1), "rotation_instead_of_reflection"),
        (_apply_motif_transform(src_cells, src_marker, rot_steps=3), "rotation_instead_of_reflection"),
        ((src_cells, src_marker), "wrong_mirror_axis"),
    ]

    prompt_svg = render_chiral_grid_svg(src_cells, src_marker, f"{short_qid}-src", mirror_line=axis)
    options, ans_id, visual_keys = _build_motif_options(rng, qid, ans_motif, distractors)

    stem = f"Which figure shows the exact mirror reflection across the {axis_desc}?"
    hints = [
        "Track the bright amber dot first—where does it land when flipped across the blue dotted line?",
        rule,
        f"Because the mirror line is {axis}, check that the reflection flips across that line without turning upside down by mistake.",
    ]
    explanation = f"Reflecting across the {axis} mirror line moves every square to its opposite side while keeping its distance from the mirror equal, matching Option {ans_id}."

    q = Question(
        id=qid,
        skill_id=skill_id,
        subject="nvr",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=stem), prompt_svg],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
        metadata={"option_visual_keys": visual_keys, "mirror_axis": axis},
    )
    validate_question(q)
    return q


@register_generator("nvr.spatial_rotation_2d")
def gen_spatial_rotation_2d(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "nvr.spatial_rotation_2d"
    qid = deterministic_id(skill_id, difficulty, seed)
    short_qid = qid.split("-")[0]
    rule = "Turning a shape keeps its handedness the same—watch out for sneaky mirror-flipped distractors that cannot be reached by rotating."

    base_cells, base_marker = rng.choice(_CHIRAL_MOTIFS)
    pre_rot = rng.choice([0, 1, 2, 3])
    src_cells, src_marker = _apply_motif_transform(base_cells, base_marker, rot_steps=pre_rot)

    if difficulty == 1:
        rot_steps = rng.choice([1, 2])
        angle_label = "90° clockwise" if rot_steps == 1 else "180° (half a turn)"
    elif difficulty == 2:
        rot_steps = rng.choice([1, 2, 3])
        angle_label = {1: "90° clockwise", 2: "180°", 3: "90° anticlockwise"}[rot_steps]
    else:
        rot_steps = rng.choice([1, 3])
        angle_label = "90° clockwise" if rot_steps == 1 else "90° anticlockwise (270° clockwise)"

    ans_motif = _apply_motif_transform(src_cells, src_marker, rot_steps=rot_steps)
    # Always include mirror-flipped decoys! (classic GL / ISEB spatial trap)
    mirror_same_rot = _apply_motif_transform(src_cells, src_marker, rot_steps=rot_steps, flip_horizontal=True)
    mirror_vert = _apply_motif_transform(src_cells, src_marker, rot_steps=rot_steps, flip_vertical=True)
    wrong_dir = _apply_motif_transform(src_cells, src_marker, rot_steps=(4 - rot_steps) % 4)
    wrong_angle = _apply_motif_transform(src_cells, src_marker, rot_steps=(rot_steps + 2) % 4)
    mirror_base = _apply_motif_transform(src_cells, src_marker, flip_horizontal=True)

    distractors = [
        (mirror_same_rot, "mirror_flip_decoy"),
        (mirror_vert, "mirror_flip_decoy"),
        (wrong_dir, "wrong_rotation_direction"),
        (wrong_angle, "wrong_rotation_angle"),
        (mirror_base, "mirror_flip_decoy"),
        (_apply_motif_transform(src_cells, src_marker, rot_steps=(rot_steps + 1) % 4), "wrong_rotation_angle"),
        (_apply_motif_transform(src_cells, src_marker, rot_steps=(rot_steps + 3) % 4), "wrong_rotation_angle"),
        (_apply_motif_transform(src_cells, src_marker, rot_steps=(rot_steps + 1) % 4, flip_horizontal=True), "mirror_flip_decoy"),
    ]

    prompt_svg = render_chiral_grid_svg(src_cells, src_marker, f"{short_qid}-src")
    options, ans_id, visual_keys = _build_motif_options(rng, qid, ans_motif, distractors)

    stem = f"Which figure shows this shape rotated by {angle_label}?"
    hints = [
        "Follow the amber dot around the 4×4 square as you turn the whole figure in your head.",
        rule,
        f"Check the two options where the amber dot lands in the right place—one is a true {angle_label} rotation and one is a mirror flip!",
    ]
    explanation = f"Turning the figure {angle_label} without flipping it produces Option {ans_id}."

    q = Question(
        id=qid,
        skill_id=skill_id,
        subject="nvr",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=stem), prompt_svg],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
        metadata={"option_visual_keys": visual_keys, "has_mirror_decoy": True},
    )
    validate_question(q)
    return q
