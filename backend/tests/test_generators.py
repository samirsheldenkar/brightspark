import re

import pytest

from app.generators import get_generator, list_generators, validate_question
from app.generators.nvr.state import ShapeState
from app.generators.vr import _load_hidden_words, verify_hidden_word_spans_boundary
from app.schemas.question import MatrixBlock, SvgBlock

ALL_GENERATORS = list_generators()


def test_exactly_24_phase1_generators_registered():
    assert len(ALL_GENERATORS) == 24
    by_subject = {}
    for key in ALL_GENERATORS:
        subj = key.split(".")[0]
        by_subject[subj] = by_subject.get(subj, 0) + 1
    assert by_subject == {"maths": 6, "english": 6, "vr": 6, "nvr": 6}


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

