import hashlib
import json
import random
import re
import uuid
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from app.schemas.question import Option, Question, SvgBlock, TextBlock

GeneratorFn = Callable[[int, int, dict[str, Any] | None], Question]

_REGISTRY: dict[str, GeneratorFn] = {}
CONTENT_DIR = Path(__file__).resolve().parents[2] / "content"
_NAMESPACE = uuid.UUID("7f3b98e1-6c4d-4f19-a9f8-5c11a8b64d01")


def register_generator(key: str) -> Callable[[GeneratorFn], GeneratorFn]:
    def decorator(fn: GeneratorFn) -> GeneratorFn:
        _REGISTRY[key] = fn
        return fn

    return decorator


def get_generator(key: str) -> GeneratorFn:
    if key not in _REGISTRY:
        raise KeyError(f"Unknown generator key: {key}")
    return _REGISTRY[key]


def list_generators() -> list[str]:
    return sorted(_REGISTRY.keys())


def deterministic_id(skill_id: str, difficulty: int, seed: int) -> str:
    return str(uuid.uuid5(_NAMESPACE, f"{skill_id}:{difficulty}:{seed}"))


@lru_cache(maxsize=1)
def get_distractor_labels() -> dict[str, str]:
    path = CONTENT_DIR / "distractors.yaml"
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return dict(data.get("distractors", {}))


def get_distractor_label(tag: str | None) -> str | None:
    if not tag:
        return None
    return get_distractor_labels().get(tag, tag.replace("_", " ").capitalize())


def build_text_mcq(
    rng: random.Random,
    correct_text: str,
    distractors: list[tuple[str, str]],
    count: int = 5,
) -> tuple[list[Option], str]:
    """Build strictly deduplicated A..D/E text options and return (options, answer_id)."""
    seen: set[str] = {correct_text.strip().lower()}
    picked: list[tuple[str, str | None]] = [(correct_text, None)]
    for text, tag in distractors:
        norm = text.strip().lower()
        if norm and norm not in seen:
            seen.add(norm)
            picked.append((text, tag))
        if len(picked) == count:
            break

    if len(picked) < count:
        raise ValueError(f"Not enough unique distractors ({len(picked)}/{count}) for '{correct_text}'")

    rng.shuffle(picked)
    labels = ["A", "B", "C", "D", "E"][:count]
    options: list[Option] = []
    answer_id = ""
    for opt_id, (text, tag) in zip(labels, picked):
        options.append(Option(id=opt_id, content=TextBlock(content=text), distractor_tag=tag))
        if tag is None:
            answer_id = opt_id
    return options, answer_id


def build_fixed_mcq(entries: list[tuple[str, str | None]]) -> tuple[list[Option], str]:
    """Build options in the given order (for formats such as GL Spot the Mistake or
    relational < / = / > comparisons). Exactly one entry has tag None."""
    if len(entries) not in (3, 4, 5) or sum(1 for _, tag in entries if tag is None) != 1:
        raise ValueError("Fixed-order MCQ needs 3-5 entries with exactly one correct answer")
    labels = ["A", "B", "C", "D", "E"]
    options = [
        Option(id=label, content=TextBlock(content=text), distractor_tag=tag)
        for label, (text, tag) in zip(labels, entries)
    ]
    answer_id = next(o.id for o in options if o.distractor_tag is None)
    return options, answer_id


_PATTERN_ID_RE = re.compile(r"pat-[A-Za-z0-9_-]+")


def question_fingerprint(q: Question) -> str:
    """Content identity of a question (prompt plus the set of options), ignoring ids,
    seeds and option order, so a session can avoid serving the same item twice."""
    prompt = json.dumps([b.model_dump() for b in q.prompt], sort_keys=True)
    options = sorted(json.dumps(o.content.model_dump(), sort_keys=True) for o in q.options)
    raw = _PATTERN_ID_RE.sub("pat-X", prompt + "|" + "|".join(options))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def _normalize_svg_for_dedup(markup: str) -> str:
    """Fallback structural SVG fingerprint when visual_keys metadata is not supplied."""
    cleaned = re.sub(r'id="pat-[^"]+"', 'id="pat-X"', markup)
    cleaned = re.sub(r'url\(#pat-[^)]+\)', 'url(#pat-X)', cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def validate_question(q: Question) -> None:
    """Strict structural & pedagogical invariant checks."""
    distractor_labels = get_distractor_labels()

    if len(q.hints) < 2:
        raise ValueError(f"{q.skill_id}: must provide at least 2 hints")
    if not q.explanation.strip():
        raise ValueError(f"{q.skill_id}: explanation must be non-empty")
    if not q.rule_summary.strip():
        raise ValueError(f"{q.skill_id}: rule_summary must be non-empty")
    if not q.prompt:
        raise ValueError(f"{q.skill_id}: prompt must contain at least one ContentBlock")

    stretch = q.metadata.get("stretch_year")
    if stretch is not None:
        bands = ["Y4", "Y5", "Y6"]
        if stretch not in bands or bands.index(stretch) <= bands.index(q.year_band):
            raise ValueError(f"{q.skill_id}: stretch_year {stretch!r} must be a later band than {q.year_band}")
        if q.difficulty != 3:
            raise ValueError(f"{q.skill_id}: above-band (stretch_year) content is only allowed at difficulty 3")

    if q.interaction == "mcq":
        is_relational_3 = (
            len(q.options) == 3
            and all(isinstance(o.content, TextBlock) for o in q.options)
            and {o.content.content.strip() for o in q.options if isinstance(o.content, TextBlock)}
            == {"<", "=", ">"}
        )
        if len(q.options) not in (4, 5) and not is_relational_3:
            raise ValueError(f"{q.skill_id}: MCQ must have 4 or 5 options, got {len(q.options)}")
        expected_ids = ["A", "B", "C", "D", "E"][: len(q.options)]
        actual_ids = [o.id for o in q.options]
        if actual_ids != expected_ids:
            raise ValueError(f"{q.skill_id}: option IDs {actual_ids} != {expected_ids}")
        matches = [o for o in q.options if o.id == q.answer]
        if len(matches) != 1:
            raise ValueError(f"{q.skill_id}: answer '{q.answer}' must match exactly one option")

        # Validate distractor tags
        for o in q.options:
            if o.id == q.answer and o.distractor_tag is not None:
                raise ValueError(f"{q.skill_id}: correct option {o.id} must not have a distractor_tag")
            if o.distractor_tag is not None and o.distractor_tag not in distractor_labels:
                raise ValueError(f"{q.skill_id}: unregistered distractor_tag '{o.distractor_tag}'")

        # Deduplication check
        if all(isinstance(o.content, TextBlock) for o in q.options):
            payloads = [o.content.content.strip().lower() for o in q.options if isinstance(o.content, TextBlock)]
            if len(set(payloads)) != len(payloads):
                raise ValueError(f"{q.skill_id}: duplicate text option payloads: {payloads}")
        elif all(isinstance(o.content, SvgBlock) for o in q.options):
            visual_keys = q.metadata.get("option_visual_keys")
            if isinstance(visual_keys, list) and len(visual_keys) == len(q.options):
                if len(set(visual_keys)) != len(visual_keys):
                    raise ValueError(f"{q.skill_id}: duplicate NVR visual_canonical_key values")
            else:
                fps = [_normalize_svg_for_dedup(o.content.markup) for o in q.options if isinstance(o.content, SvgBlock)]
                if len(set(fps)) != len(fps):
                    raise ValueError(f"{q.skill_id}: duplicate SVG option markups")
    else:
        if not q.answer.strip():
            raise ValueError(f"{q.skill_id}: non-MCQ answer must be non-empty")
        if q.options:
            raise ValueError(f"{q.skill_id}: non-MCQ question must have empty options list")

