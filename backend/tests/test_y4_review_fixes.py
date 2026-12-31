"""Regression tests for the Year 4 completion review fixes."""
from datetime import timedelta
import re
from collections import Counter

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.models import PendingQuestion
from app.generators import get_generator
from app.generators.base import question_fingerprint
from app.generators.maths_y4b import _TRIANGLE_ALSO_TRUE
from app.schemas.question import Question
from tests.test_api import client  # noqa: F401

SEEDS = range(400)


def _text(q: Question) -> str:
    return " ".join(b.content for b in q.prompt if b.type == "text")


def _options(q: Question) -> dict[str, str]:
    return {o.id: o.content.content for o in q.options if o.content.type == "text"}


def test_spot_the_mistake_letters_match_segments():
    g = get_generator("english.spelling_patterns")
    checked = 0
    for seed in SEEDS:
        q = g(3, seed, None)
        if "Spot the spelling mistake" not in _text(q):
            continue
        checked += 1
        opts = _options(q)
        assert opts["E"] == "No mistake"
        segments = dict(re.findall(r"\(([A-D])\) ([^|]+?)(?: \||$)", _text(q)))
        assert set(segments) == set("ABCD")
        for letter in "ABCD":
            assert opts[letter] == segments[letter].strip()
    assert checked > 0


def test_shape_names_have_one_true_answer():
    g = get_generator("maths.shape_angles_symmetry")
    checked_tri = 0
    for seed in SEEDS:
        q = g(1, seed, None)
        stem = _text(q)
        opts = _options(q)
        correct = opts.get(q.answer)
        assert "most exact name" in stem
        if correct in _TRIANGLE_ALSO_TRUE:
            checked_tri += 1
            for oid, name in opts.items():
                if oid != q.answer:
                    assert name not in _TRIANGLE_ALSO_TRUE[correct], (seed, correct, name)
    assert checked_tri > 0


def test_key_fraction_reverse_questions_include_simple_fraction_distractors():
    g = get_generator("maths.fractions_decimals")
    simple_set = {"1/2", "1/4", "3/4", "1/5", "2/5", "3/5", "1/3", "2/3"}
    checked = 0
    for seed in SEEDS:
        q = g(1, seed, None)
        stem = _text(q)
        if not stem.startswith("Which fraction is equal to "):
            continue
        opts = _options(q)
        correct = opts[q.answer]
        if correct in {"1/2", "1/4", "3/4"}:
            checked += 1
            wrong_simple = [v for oid, v in opts.items() if oid != q.answer and v in simple_set]
            assert len(wrong_simple) >= 2, (seed, stem, opts)
    assert checked > 0


def test_shape_level_three_includes_symmetry_completion_with_one_answer():
    g = get_generator("maths.shape_angles_symmetry")
    found = 0
    for seed in SEEDS:
        q = g(3, seed, None)
        if all(o.content.type == "svg" for o in q.options):
            found += 1
            assert sum(1 for o in q.options if o.distractor_tag is None) == 1
            assert len({o.content.markup for o in q.options}) == len(q.options)
    assert found > 0


def test_shape_level_two_includes_ordering_angles():
    g = get_generator("maths.shape_angles_symmetry")
    assert any("in order of size" in _text(g(2, s, None)) for s in SEEDS)


@pytest.mark.parametrize("difficulty", [1, 2, 3])
def test_mtc_items_are_multiplication_facts_from_2_to_12(difficulty):
    g = get_generator("maths.times_tables_inverse")
    for seed in SEEDS:
        q = g(difficulty, seed, {"mtc": True})
        m = re.fullmatch(r"(\d+) × (\d+) =", _text(q))
        assert m, _text(q)
        a, b = int(m.group(1)), int(m.group(2))
        assert 2 <= a <= 12 and 2 <= b <= 12
        assert q.answer == str(a * b)


def test_no_zero_denominators_in_fraction_options():
    g = get_generator("maths.fractions_decimals")
    for level in (1, 2, 3):
        for seed in SEEDS:
            for text in _options(g(level, seed, None)).values():
                assert not re.search(r"/0\b", text), (level, seed, text)


def test_no_singular_plural_slips_in_translation():
    g = get_generator("maths.coordinates_translation")
    for seed in SEEDS:
        assert "1 squares" not in _text(g(2, seed, None))


@pytest.mark.parametrize(
    ("skill", "level", "marker"),
    [
        ("maths.fractions_decimals", 1, "Which fraction is equal to"),
        ("maths.fractions_decimals", 3, "£"),
        ("maths.measures_conversion", 1, "into kilometres"),
        ("maths.measures_conversion", 3, "difference between the two"),
        ("maths.coordinates_translation", 1, "Which point is at"),
        ("maths.data_handling", 1, "pictogram"),
        ("maths.data_handling", 2, "table"),
    ],
)
def test_new_sub_topics_are_generated(skill, level, marker):
    g = get_generator(skill)
    assert any(marker in _text(g(level, s, None)) for s in SEEDS)


def test_decimal_money_answers_are_correct():
    g = get_generator("maths.fractions_decimals")
    for seed in SEEDS:
        q = g(3, seed, None)
        stem = _text(q)
        prices = [int(p.replace(".", "")) for p in re.findall(r"£(\d+\.\d\d)", stem)]
        answer = int(_options(q)[q.answer].lstrip("£").replace(".", ""))
        if "altogether" in stem:
            assert answer == prices[0] + prices[1]
        elif "change" in stem:
            paid = int(re.search(r"£(\d+) note", stem).group(1)) * 100
            assert answer == paid - prices[0]


def test_pictogram_answers_use_the_key():
    g = get_generator("maths.data_handling")
    for seed in SEEDS:
        q = g(1, seed, None)
        if "pictogram" not in _text(q):
            continue
        svg = q.prompt[1]
        key = int(re.search(r"one circle = (\d+)", svg.alt_text).group(1))
        label = re.search(r"for (\w+)\?", _text(q)).group(1)
        circles = float(re.search(rf"{label} ([\d.]+) circles", svg.alt_text).group(1))
        assert int(q.answer) == int(circles * key)


@pytest.mark.parametrize(
    "skill_id",
    [
        "maths.four_operations",
        "maths.fractions_decimals",
        "maths.measures_conversion",
        "maths.shape_angles_symmetry",
        "maths.coordinates_translation",
        "maths.data_handling",
        "english.spelling_patterns",
        "english.grammar_sentences",
        "english.comprehension_retrieval",
    ],
)
def test_single_skill_session_of_30_never_repeats_a_question(client: TestClient, skill_id):  # noqa: F811
    subject = skill_id.split(".")[0]
    s = client.post(
        "/api/sessions",
        json={
            "mode": "practice",
            "year_band": "Y4",
            "subject_filter": subject,
            "skill_filter": skill_id,
            "target_count": 30,
        },
    ).json()
    for _ in range(30):
        q = client.get(f"/api/sessions/{s['id']}/next").json()
        assert q["skill_id"] == skill_id
        g = client.post(
            f"/api/sessions/{s['id']}/grade",
            json={"question_id": q["id"], "response": "A", "time_ms": 500},
        )
        assert g.status_code == 200
    with Session(client.test_engine) as db:
        rows = db.exec(select(PendingQuestion.question_json).where(PendingQuestion.session_id == s["id"])).all()
    questions = [Question.model_validate_json(r) for r in rows]
    assert len(questions) == 30
    dupes = [fp for fp, n in Counter(question_fingerprint(q) for q in questions).items() if n > 1]
    assert not dupes
    if skill_id.startswith("english.comprehension"):
        assert len({q.metadata["passage_question_id"] for q in questions}) == 30


def test_skill_filter_is_length_capped(client: TestClient):  # noqa: F811
    r = client.post(
        "/api/sessions",
        json={"mode": "practice", "year_band": "Y4", "skill_filter": "x" * 65},
    )
    assert r.status_code == 422


def test_reserved_mtc_question_reports_elapsed_ms(client: TestClient):  # noqa: F811
    mtc = client.post(
        "/api/sessions",
        json={"mode": "sprint", "year_band": "Y4", "subject_filter": "maths", "preset": "mtc"},
    ).json()
    sid = mtc["id"]
    first = client.get(f"/api/sessions/{sid}/next").json()
    assert first["elapsed_ms"] == 0

    with Session(client.test_engine) as db:
        pq = db.get(PendingQuestion, first["id"])
        pq.created_at = pq.created_at - timedelta(seconds=4)
        db.add(pq)
        db.commit()

    reloaded = client.get(f"/api/sessions/{sid}/next").json()
    assert reloaded["id"] == first["id"]
    assert 3500 <= reloaded["elapsed_ms"] <= 6000


@pytest.mark.parametrize("difficulty", [1, 2, 3])
def test_nvr_series_shading_is_never_an_unseen_hidden_cycle(difficulty):
    g = get_generator("nvr.series_single")
    alternating_seen = 0
    for seed in SEEDS:
        q = g(difficulty, seed, None)
        matrix = q.prompt[1]
        shown_fills = [c.content.alt_text.split()[1] for c in matrix.cells if c.content is not None]
        ans_opt = next(o for o in q.options if o.id == q.answer)
        ans_fill = ans_opt.content.alt_text.split()[1]
        assert len(shown_fills) == 3
        assert ans_fill in shown_fills, (difficulty, seed, shown_fills, ans_fill)
        if len(set(shown_fills)) == 1:
            assert ans_fill == shown_fills[0]
        else:
            alternating_seen += 1
            assert shown_fills[0] == shown_fills[2] != shown_fills[1]
            assert ans_fill == shown_fills[1]
    assert alternating_seen > 0


def test_learn_retries_track_attempt_number_and_eliminated_options(client: TestClient):  # noqa: F811
    s = client.post(
        "/api/sessions",
        json={"mode": "learn", "year_band": "Y4", "subject_filter": "english", "target_count": 5},
    ).json()
    q = client.get(f"/api/sessions/{s['id']}/next").json()
    with Session(client.test_engine) as db:
        pq = db.get(PendingQuestion, q["id"])
        real_q = Question.model_validate_json(pq.question_json)
    wrong_ids = [o.id for o in real_q.options if o.id != real_q.answer]

    g1 = client.post(
        f"/api/sessions/{s['id']}/grade",
        json={"question_id": q["id"], "response": wrong_ids[0], "time_ms": 1000},
    ).json()
    assert g1["is_correct"] is False
    assert g1["attempt_number"] == 1
    assert g1["max_attempts"] == 3
    assert g1["can_retry"] is True
    assert g1["eliminated_options"] == [wrong_ids[0]]

    g2 = client.post(
        f"/api/sessions/{s['id']}/grade",
        json={"question_id": q["id"], "response": wrong_ids[1], "time_ms": 1200},
    ).json()
    assert g2["is_correct"] is False
    assert g2["attempt_number"] == 2
    assert g2["max_attempts"] == 3
    assert g2["can_retry"] is True
    assert g2["eliminated_options"] == [wrong_ids[0], wrong_ids[1]]

    g3 = client.post(
        f"/api/sessions/{s['id']}/grade",
        json={"question_id": q["id"], "response": real_q.answer, "time_ms": 1500},
    ).json()
    assert g3["is_correct"] is True
    assert g3["attempt_number"] == 3
    assert g3["max_attempts"] == 3
    assert g3["can_retry"] is False
    assert g3["eliminated_options"] == [wrong_ids[0], wrong_ids[1]]


def test_l_shape_is_clearly_asymmetric_so_rotation_never_looks_like_reflection():
    from app.generators.nvr.state import ShapeState
    from app.generators.nvr.svg_render import render_shape_svg

    svg = render_shape_svg(ShapeState(kind="l_shape", rotation_deg=0, fill="empty"), "test-l")
    m = re.search(r'points="([^"]+)"', svg.markup)
    assert m
    coords = [tuple(map(float, pair.split(","))) for pair in m.group(1).split()]
    width = max(x for x, _ in coords) - min(x for x, _ in coords)
    height = max(y for _, y in coords) - min(y for _, y in coords)
    # Height must be at least 1.6x width so a 90° turn (tall <-> wide) cannot look like a mirror flip.
    assert height / width >= 1.6, (width, height)


@pytest.mark.parametrize(
    ("skill", "level", "marker"),
    [
        ("maths.place_value_rounding", 1, "point P represent on this number line"),
        ("maths.place_value_rounding", 1, "1,000"),
        ("maths.place_value_rounding", 2, "point P represent on this number line"),
        ("maths.place_value_rounding", 2, "flexible partitioning"),
        ("maths.place_value_rounding", 3, "point P represent on this number line"),
        ("maths.times_tables_inverse", 2, "using <, = or >"),
        ("maths.times_tables_inverse", 3, "Multiply these three numbers together"),
        ("maths.times_tables_inverse", 3, "Divide using partitioning"),
        ("maths.elapsed_time", 1, "12-hour digital clock"),
        ("maths.elapsed_time", 2, "24-hour clock"),
        ("maths.four_operations", 1, "Complete the subtraction fact"),
        ("maths.four_operations", 1, "bar model"),
        ("maths.four_operations", 1, "Work out mentally"),
        ("maths.four_operations", 2, "Use rounding to help you solve"),
        ("maths.four_operations", 2, "equal parts"),
        ("maths.four_operations", 3, "three-part bar model"),
        ("maths.fractions_decimals", 2, "1 − "),
        ("maths.fractions_decimals", 3, "to make 1 whole"),
    ],
)
def test_atom_and_white_rose_y4_variants_are_generated(skill, level, marker):
    g = get_generator(skill)
    assert any(marker in _text(g(level, s, None)) for s in SEEDS)


def test_relational_comparisons_have_three_fixed_symbol_options_and_correct_answer():
    g = get_generator("maths.times_tables_inverse")
    checked = 0
    for level in (2, 3):
        for seed in SEEDS:
            q = g(level, seed, None)
            stem = _text(q)
            if "using <, = or >" not in stem:
                continue
            checked += 1
            opts = _options(q)
            assert opts == {"A": "<", "B": "=", "C": ">"}
            expr_line = stem.split("\n\n", 1)[1]
            lhs_s, rhs_s = [p.strip() for p in expr_line.split("□")]
            lhs = eval(lhs_s.replace("×", "*").replace("−", "-"))
            rhs = eval(rhs_s.replace("×", "*").replace("−", "-"))
            expected = "<" if lhs < rhs else (">" if lhs > rhs else "=")
            assert opts[q.answer] == expected, (level, seed, stem, lhs, rhs, opts[q.answer])
    assert checked >= 50
