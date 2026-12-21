import re

import pytest

from app.generators import get_generator, list_generators, validate_question
from app.generators.base import get_distractor_labels
from app.generators.english import _load_passages
from app.generators.nvr.state import ShapeState
from app.generators.vr import (
    _load_hidden_words,
    known_compound_words,
    verify_hidden_word_spans_boundary,
)
from app.schemas.question import MatrixBlock, SvgBlock, TextBlock

ALL_GENERATORS = list_generators()


def test_exactly_32_year4_phase1b_generators_registered():
    assert len(ALL_GENERATORS) == 32
    by_subject = {}
    for key in ALL_GENERATORS:
        subj = key.split(".")[0]
        by_subject[subj] = by_subject.get(subj, 0) + 1
    assert by_subject == {"maths": 12, "english": 8, "vr": 6, "nvr": 6}


def test_all_hidden_words_span_adjacent_word_boundary():
    items = _load_hidden_words()
    assert len(items) >= 40
    for entry in items:
        assert len(entry["answer"]) == 4
        assert verify_hidden_word_spans_boundary(entry["sentence"], entry["answer"]), (
            f"Hidden word '{entry['answer']}' does not span word boundary in: {entry['sentence']}"
        )


@pytest.mark.parametrize("generator_key", ALL_GENERATORS)
def test_generator_property_200_seeds_x_3_levels(generator_key: str):
    fn = get_generator(generator_key)
    for difficulty in (1, 2, 3):
        for seed in range(1, 201):
            q = fn(difficulty, seed, None)
            validate_question(q)
            assert q.skill_id == generator_key
            assert q.difficulty == difficulty
            assert q.seed == seed
            assert q.year_band == "Y4"

        # Deterministic replay check on fixed seed
        q1 = fn(difficulty, 42, None)
        q2 = fn(difficulty, 42, None)
        assert q1.model_dump() == q2.model_dump()


def test_nvr_symmetry_canonical_key_detects_visual_equivalence():
    # Rotating or flipping a circle produces identical visual appearance
    c0 = ShapeState(kind="circle", rotation_deg=0, fill="solid", flipped_x=False)
    c90 = ShapeState(kind="circle", rotation_deg=90, fill="solid", flipped_x=True)
    assert c0.visual_canonical_key() == c90.visual_canonical_key()

    # Rotating/flipping a symmetric square produces identical visual appearance
    s0 = ShapeState(kind="square", rotation_deg=0, fill="striped")
    s180 = ShapeState(kind="square", rotation_deg=180, fill="striped", flipped_x=True)
    assert s0.visual_canonical_key() == s180.visual_canonical_key()

    # Chiral L-shape: flipped version must NEVER collide with any pure rotation
    l_rotations = {
        ShapeState(kind="l_shape", rotation_deg=r, fill="solid", flipped_x=False).visual_canonical_key()
        for r in (0, 90, 180, 270)
    }
    l_flipped = {
        ShapeState(kind="l_shape", rotation_deg=r, fill="solid", flipped_x=True).visual_canonical_key()
        for r in (0, 90, 180, 270)
    }
    assert len(l_rotations) == 4
    assert len(l_flipped) == 4
    assert l_rotations.isdisjoint(l_flipped)


def test_nvr_svg_pattern_ids_are_dom_isolated():
    for key in [k for k in ALL_GENERATORS if k.startswith("nvr.")]:
        fn = get_generator(key)
        for seed in range(1, 25):
            q = fn(2, seed, None)
            pattern_ids: list[str] = []
            for block in q.prompt:
                if isinstance(block, SvgBlock):
                    pattern_ids.extend(re.findall(r'id="(pat-[^"]+)"', block.markup))
                elif isinstance(block, MatrixBlock):
                    for cell in block.cells:
                        if isinstance(cell.content, SvgBlock):
                            pattern_ids.extend(re.findall(r'id="(pat-[^"]+)"', cell.content.markup))
            for opt in q.options:
                if isinstance(opt.content, SvgBlock):
                    pattern_ids.extend(re.findall(r'id="(pat-[^"]+)"', opt.content.markup))
            assert len(pattern_ids) == len(set(pattern_ids)), f"Duplicate SVG pattern IDs in {key}: {pattern_ids}"


def test_spatial_rotation_always_includes_mirror_flip_decoy():
    fn = get_generator("nvr.spatial_rotation_2d")
    for d in (1, 2, 3):
        for seed in range(1, 40):
            q = fn(d, seed, None)
            tags = [opt.distractor_tag for opt in q.options if opt.id != q.answer]
            assert "mirror_flip_decoy" in tags


def test_nvr_analogies_and_matrix_fill_rules_are_logically_deducible():
    # Every fill-based analogy/matrix must either apply the exact same (f1 -> f2) across both rows,
    # OR use the universal binary white <-> black (empty <-> solid) inversion.
    for key in ("nvr.analogies", "nvr.matrix_2x2"):
        fn = get_generator(key)
        for d in (1, 2, 3):
            for seed in range(1, 100):
                q = fn(d, seed, None)
                assert "striped ↔ dotted" not in q.explanation
                matrix = next(b for b in q.prompt if isinstance(b, MatrixBlock))
                row0 = [c.content for c in matrix.cells if c.row == 0 and isinstance(c.content, SvgBlock)]
                row1 = [c.content for c in matrix.cells if c.row == 1 and isinstance(c.content, SvgBlock)]
                ans_opt = next(o for o in q.options if o.id == q.answer)
                assert isinstance(ans_opt.content, SvgBlock)
                assert len(row0) == 2 and len(row1) == 1
                # Extract fill keywords from alt_text ("1 solid l_shape...")
                f_a = row0[0].alt_text.split()[1]
                f_b = row0[1].alt_text.split()[1]
                f_c = row1[0].alt_text.split()[1]
                f_d = ans_opt.content.alt_text.split()[1]
                if f_a != f_b:
                    same_rule = (f_a == f_c and f_b == f_d)
                    binary_invert = ({f_a, f_b} == {"empty", "solid"} and {f_c, f_d} == {"empty", "solid"})
                    assert same_rule or binary_invert, (
                        f"{key} L{d} seed={seed}: illogical fill pair ({f_a}->{f_b}) vs ({f_c}->{f_d})"
                    )


def _option_texts(q):
    return {o.id: o.content.content for o in q.options if isinstance(o.content, TextBlock)}


def test_compound_grid_has_exactly_one_real_word_and_no_answer_leak():
    valid = known_compound_words()
    fn = get_generator("vr.compound_words")
    for d in (1, 2, 3):
        for seed in range(1, 301):
            q = fn(d, seed, None)
            stem = q.prompt[0].content
            m = re.search(r"List 1: \( (.+?) \)\s+List 2: \( (.+?) \)", stem)
            assert m, stem
            lefts = m.group(1).split(", ")
            rights = m.group(2).split(", ")
            real = [(lf, rt) for lf in lefts for rt in rights if (lf + rt).lower() in valid]
            assert len(real) == 1, f"L{d} seed={seed}: ambiguous grid {real}"
            texts = _option_texts(q)
            assert texts[q.answer] == f"{real[0][0]} + {real[0][1]}"
            assert all("(" not in t for t in texts.values())


def test_odd_one_out_level3_is_two_odd_ones_out():
    fn = get_generator("vr.odd_one_out")
    for seed in range(1, 201):
        q = fn(3, seed, None)
        words = q.prompt[0].content.split("\n\n", 1)[1].split(", ")
        assert len(words) == 5
        for text in _option_texts(q).values():
            a, b = text.split(" and ")
            assert a in words and b in words and a != b
            assert words.index(a) < words.index(b)
        tags = {o.distractor_tag for o in q.options if o.id != q.answer}
        assert "partial_odd_pair" in tags


def test_comprehension_passage_bank_covers_genres_and_question_types():
    passages = _load_passages()
    assert len(passages) >= 8
    genres = [p["genre"] for p in passages]
    assert genres.count("non-fiction") >= 2
    assert genres.count("poetry") >= 1
    all_tags = set()
    for p in passages:
        assert len(p["questions"]) >= 6, p["id"]
        for qd in p["questions"]:
            all_tags.add(qd["skill_tag"])
            for line in qd.get("highlight_lines", []):
                assert 1 <= line <= len(p["paragraphs"]), (p["id"], qd["id"])
    assert {"retrieval", "inference", "vocab_in_context", "summary"} <= all_tags


def test_stretch_year_only_at_level3_and_tagged_where_expected():
    for key in ALL_GENERATORS:
        fn = get_generator(key)
        for d in (1, 2):
            for seed in range(1, 101):
                assert "stretch_year" not in fn(d, seed, None).metadata, (key, d, seed)
    perim = get_generator("maths.perimeter_area")
    for seed in range(1, 101):
        assert perim(3, seed, None).metadata.get("stretch_year") == "Y5"
    pv = get_generator("maths.place_value_rounding")
    seen_five_digit = False
    for seed in range(1, 201):
        q = pv(3, seed, None)
        if re.search(r"\d{2},\d{3}", q.prompt[0].content):
            seen_five_digit = True
            assert q.metadata.get("stretch_year") == "Y5"
    assert seen_five_digit


def test_validate_question_rejects_misplaced_stretch_year():
    q = get_generator("maths.perimeter_area")(1, 1, None)
    with pytest.raises(ValueError):
        validate_question(q.model_copy(update={"metadata": {"stretch_year": "Y5"}}))
    q3 = get_generator("maths.perimeter_area")(3, 1, None)
    with pytest.raises(ValueError):
        validate_question(q3.model_copy(update={"metadata": {"stretch_year": "Y4"}}))


def test_fronted_adverbial_comma_errors_use_misplaced_comma_tag():
    fn = get_generator("english.apostrophes_punctuation")
    tags = set()
    for d in (1, 2, 3):
        for seed in range(1, 201):
            tags.update(o.distractor_tag for o in fn(d, seed, None).options)
    assert "misplaced_comma" in tags
    assert "misplaced_comma" in get_distractor_labels()


def test_english_word_banks_meet_section_11_volume_minimums():
    from app.generators.english import _load_spelling_grammar, _load_word_banks

    wb = _load_word_banks()
    sg = _load_spelling_grammar()
    assert len(wb["synonyms_antonyms"]) >= 60
    assert len(wb["homophones"]) >= 30
    assert len(wb["word_classes"]) >= 30
    assert len(wb["apostrophes_punctuation"]) >= 30
    assert len(sg["spelling_patterns"]) >= 30
    assert len(sg["grammar_sentences"]) >= 30


@pytest.mark.parametrize(
    "skill_id",
    [
        "english.synonyms_antonyms",
        "english.homophones",
        "english.word_classes",
        "english.apostrophes_punctuation",
        "english.spelling_patterns",
        "english.grammar_sentences",
    ],
)
def test_english_bank_skills_zero_repeats_across_30_questions_at_every_difficulty(skill_id: str):
    fn = get_generator(skill_id)
    for d in (1, 2, 3):
        seen_keys: list[str] = []
        for idx in range(30):
            q = fn(d, 1000 + idx, {"exclude_item_keys": seen_keys})
            key = q.metadata.get("item_key")
            assert key is not None and key not in seen_keys, (
                f"{skill_id} L{d} repeated item {key} on draw {idx + 1}"
            )
            if d < 3:
                assert "stretch_year" not in q.metadata
            seen_keys.append(key)


def test_phase1b_year4_coverage_matches_skills_yaml():
    import yaml
    from app.generators.base import CONTENT_DIR

    skills = yaml.safe_load((CONTENT_DIR / "skills.yaml").open("r", encoding="utf-8"))["skills"]
    y4_ids = {s["id"] for s in skills if s["year_band"] == "Y4"}
    expected_p1b = {
        "maths.four_operations",
        "maths.fractions_decimals",
        "maths.measures_conversion",
        "maths.shape_angles_symmetry",
        "maths.coordinates_translation",
        "maths.data_handling",
        "english.spelling_patterns",
        "english.grammar_sentences",
    }
    assert expected_p1b <= y4_ids
    assert y4_ids == set(ALL_GENERATORS)

