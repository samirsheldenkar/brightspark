import random
import re
from functools import lru_cache
from typing import Any

import yaml

from app.generators.base import (
    CONTENT_DIR,
    build_fixed_mcq,
    build_text_mcq,
    deterministic_id,
    register_generator,
    validate_question,
)
from app.schemas.question import PassageBlock, Question, TextBlock


@lru_cache(maxsize=1)
def _load_word_banks() -> dict[str, Any]:
    with (CONTENT_DIR / "english" / "word_banks.yaml").open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache(maxsize=1)
def _load_spelling_grammar() -> dict[str, Any]:
    with (CONTENT_DIR / "english" / "spelling_grammar.yaml").open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache(maxsize=1)
def _load_passages() -> list[dict[str, Any]]:
    with (CONTENT_DIR / "english" / "passages.yaml").open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return list(data.get("passages", []))


def _pick_bank_item(
    rng: random.Random,
    skill_id: str,
    items: list[dict[str, Any]],
    difficulty: int,
    params: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], str]:
    """Select a bank entry calibrated to `difficulty` without repeating `exclude_item_keys`.

    Respects the Curriculum Ceiling Rule: items carrying `stretch_year` are ONLY eligible
    at `difficulty == 3`, even during anti-repeat spillover.
    """
    exclude = set((params or {}).get("exclude_item_keys", []))
    indexed = [(f"{skill_id}:{i}", it) for i, it in enumerate(items)]

    def _allowed(it: dict[str, Any]) -> bool:
        return difficulty == 3 or not it.get("stretch_year")

    # 1. Unseen at level <= difficulty (prefer exact level first, then lower levels)
    exact_unseen = [p for p in indexed if p[0] not in exclude and p[1]["level"] == difficulty and _allowed(p[1])]
    if exact_unseen:
        key, item = rng.choice(exact_unseen)
        return item, key

    le_unseen = [p for p in indexed if p[0] not in exclude and p[1]["level"] <= difficulty and _allowed(p[1])]
    if le_unseen:
        key, item = rng.choice(le_unseen)
        return item, key

    # 2. Spill over to remaining unseen in-band items (never stretch_year below L3)
    in_band_unseen = [p for p in indexed if p[0] not in exclude and _allowed(p[1])]
    if in_band_unseen:
        key, item = rng.choice(in_band_unseen)
        return item, key

    # 3. Fallback if the entire bank was exhausted
    fallback = [p for p in indexed if p[1]["level"] <= difficulty and _allowed(p[1])] or indexed
    key, item = rng.choice(fallback)
    return item, key


@register_generator("english.synonyms_antonyms")
def gen_synonyms_antonyms(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "english.synonyms_antonyms"
    rule = "A synonym has nearly the same meaning, while an antonym means the opposite—check the word class matches too."

    items = _load_word_banks()["synonyms_antonyms"]
    entry, item_key = _pick_bank_item(rng, skill_id, items, difficulty, params)

    mode = entry["mode"]
    word = entry["word"]
    answer = entry["answer"]
    distractors = [(text, tag) for text, tag in entry["distractors"]]
    options, ans_id = build_text_mcq(rng, answer, distractors, count=5)

    if mode == "synonym":
        stem = f"Choose the word that is CLOSEST in meaning (synonym) to:  {word.upper()}"
        hints = [
            f"Think of a sentence using the word '{word}' and test which option could replace it.",
            rule,
            f"Watch out for antonyms! We want a word meaning the SAME as '{word}'.",
        ]
        explanation = f"'{answer}' is closest in meaning (a synonym) to '{word}'."
    else:
        stem = f"Choose the word that is OPPOSITE in meaning (antonym) to:  {word.upper()}"
        hints = [
            f"First check what '{word}' means, then look for the exact opposite.",
            rule,
            f"Don't pick a synonym by mistake—we want the OPPOSITE of '{word}'.",
        ]
        explanation = f"'{answer}' means the opposite (an antonym) of '{word}'."

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="english",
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
        metadata={"item_key": item_key},
    )
    validate_question(q)
    return q


@register_generator("english.homophones")
def gen_homophones(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "english.homophones"
    rule = "Homophones sound alike but have different meanings and spellings—read the whole sentence to check which meaning fits."

    items = _load_word_banks()["homophones"]
    entry, item_key = _pick_bank_item(rng, skill_id, items, difficulty, params)

    answer = entry["answer"]
    distractors = [(opt, "homophone_confusion") for opt in entry["options"] if opt != answer]
    options, ans_id = build_text_mcq(rng, answer, distractors, count=len(entry["options"]))

    stem = f"Choose the correct spelling to complete the sentence:\n\n\"{entry['sentence']}\""
    hints = [
        "Read the full sentence and ask what job the missing word does.",
        rule,
        entry["hint"],
    ]

    meta: dict[str, Any] = {"item_key": item_key}
    if entry.get("stretch_year"):
        meta["stretch_year"] = entry["stretch_year"]

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="english",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=stem)],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=entry["explanation"],
        rule_summary=rule,
        metadata=meta,
    )
    validate_question(q)
    return q


@register_generator("english.word_classes")
def gen_word_classes(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "english.word_classes"
    rule = "Check what job the word does in the sentence—nouns name things, verbs show actions/states, adjectives describe nouns, and adverbs describe verbs."

    items = _load_word_banks()["word_classes"]
    entry, item_key = _pick_bank_item(rng, skill_id, items, difficulty, params)

    answer = entry["answer"]
    distractors = [(opt, "wrong_word_class") for opt in entry["options"] if opt != answer]
    options, ans_id = build_text_mcq(rng, answer, distractors, count=5)

    stem = (
        f"What word class is the highlighted word '{entry['target']}' in this sentence?\n\n"
        f"\"{entry['sentence']}\""
    )
    hints = [
        f"Look at the words directly around '{entry['target']}' to see what job it is doing.",
        rule,
        f"Ask: is '{entry['target']}' naming something, describing something, showing an action, or linking ideas?",
    ]

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="english",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=stem)],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=entry["explanation"],
        rule_summary=rule,
        metadata={"item_key": item_key},
    )
    validate_question(q)
    return q


@register_generator("english.apostrophes_punctuation")
def gen_apostrophes_punctuation(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "english.apostrophes_punctuation"
    rule = "Use an apostrophe for missing letters (don't) or ownership (the dog's bowl), never just to make a plain plural."

    items = _load_word_banks()["apostrophes_punctuation"]
    entry, item_key = _pick_bank_item(rng, skill_id, items, difficulty, params)

    distractors = [(text, tag) for text, tag in entry["distractors"]]
    options, ans_id = build_text_mcq(rng, entry["answer"], distractors, count=5)

    hints = [
        "Read each sentence carefully and spot any misplaced apostrophes, commas, or speech marks.",
        rule,
        entry["hint"],
    ]

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="english",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=entry["prompt"])],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=entry["explanation"],
        rule_summary=rule,
        metadata={"item_key": item_key},
    )
    validate_question(q)
    return q


_SEGMENT_RE = re.compile(r"^([A-D]): (.+)$")


def _spot_the_mistake_entries(
    answer: str, distractors: list[tuple[str, str]]
) -> list[tuple[str, str | None]] | None:
    """Map a Spot-the-Mistake item onto fixed slots A-D (segments) and E (No mistake)."""
    slots: dict[str, tuple[str, str | None]] = {}
    for text, tag in [(answer, None), *distractors]:
        m = _SEGMENT_RE.match(text.strip())
        if m:
            slots[m.group(1)] = (m.group(2), tag)
        elif text.strip().lower() == "no mistake":
            slots["E"] = ("No mistake", tag)
        else:
            return None
    if set(slots) != set("ABCDE"):
        return None
    return [slots[k] for k in "ABCDE"]


@register_generator("english.spelling_patterns")
def gen_spelling_patterns(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "english.spelling_patterns"
    rule = "Break tricky words into prefix + root + suffix, and read each segment letter by letter when spotting a spelling mistake."

    items = _load_spelling_grammar()["spelling_patterns"]
    entry, item_key = _pick_bank_item(rng, skill_id, items, difficulty, params)

    raw_distractors = entry["distractors"]
    if raw_distractors and isinstance(raw_distractors[0], list):
        distractors = [(text, tag) for text, tag in raw_distractors]
    else:
        default_tag = entry.get("tag", "statutory_spelling_error")
        distractors = [(text, default_tag) for text in raw_distractors]

    fixed = _spot_the_mistake_entries(entry["answer"], distractors)
    if fixed is not None:
        options, ans_id = build_fixed_mcq(fixed)
    else:
        options, ans_id = build_text_mcq(rng, entry["answer"], distractors, count=5)
    hints = [
        "Sound out each syllable slowly and check common prefix/suffix rules or silent letters.",
        rule,
        entry["hint"],
    ]

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="english",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=entry["prompt"])],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=entry["explanation"],
        rule_summary=rule,
        metadata={"item_key": item_key},
    )
    validate_question(q)
    return q


@register_generator("english.grammar_sentences")
def gen_grammar_sentences(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "english.grammar_sentences"
    rule = "Check that verbs match their subject in Standard English, use 'an' before a vowel sound, and keep pronouns clear."

    items = _load_spelling_grammar()["grammar_sentences"]
    entry, item_key = _pick_bank_item(rng, skill_id, items, difficulty, params)

    distractors = [(text, tag) for text, tag in entry["distractors"]]
    options, ans_id = build_text_mcq(rng, entry["answer"], distractors, count=5)
    hints = [
        "Read the sentence aloud in your head—check verb forms, tense, and whether every pronoun is crystal clear.",
        rule,
        entry["hint"],
    ]

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="english",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=entry["prompt"])],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=entry["explanation"],
        rule_summary=rule,
        metadata={"item_key": item_key},
    )
    validate_question(q)
    return q


def _gen_comprehension(
    skill_id: str,
    skill_tags: tuple[str, ...],
    rule: str,
    difficulty: int,
    seed: int,
    params: dict[str, Any] | None = None,
) -> Question:
    rng = random.Random(seed)
    passages = _load_passages()

    preferred_passage_id = (params or {}).get("passage_id")
    exclude_q_ids = set((params or {}).get("exclude_question_ids", []))

    candidates: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for p in passages:
        for q_item in p["questions"]:
            if q_item["skill_tag"] in skill_tags and q_item["id"] not in exclude_q_ids:
                candidates.append((p, q_item))

    # Fallback if all excluded
    if not candidates:
        for p in passages:
            for q_item in p["questions"]:
                if q_item["skill_tag"] in skill_tags:
                    candidates.append((p, q_item))

    if preferred_passage_id:
        same_p = [c for c in candidates if c[0]["id"] == preferred_passage_id]
        if same_p:
            candidates = same_p

    # Prefer difficulty-appropriate questions if available
    by_level = [c for c in candidates if c[1]["level"] <= difficulty]
    passage, q_item = rng.choice(by_level or candidates)

    distractors = [(text, tag) for text, tag in q_item["distractors"]]
    options, ans_id = build_text_mcq(rng, q_item["answer"], distractors, count=5)

    passage_block = PassageBlock(
        title=passage["title"],
        paragraphs=passage["paragraphs"],
        numbered_lines=True,
        highlight_lines=q_item.get("highlight_lines", []),
    )

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="english",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[passage_block, TextBlock(content=q_item["stem"])],
        options=options,
        answer=ans_id,
        hints=list(q_item["hints"]),
        explanation=q_item["explanation"],
        rule_summary=rule,
        metadata={"passage_id": passage["id"], "passage_question_id": q_item["id"]},
    )
    validate_question(q)
    return q


@register_generator("english.comprehension_retrieval")
def gen_comprehension_retrieval(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    return _gen_comprehension(
        skill_id="english.comprehension_retrieval",
        skill_tags=("retrieval",),
        rule="Scan the numbered paragraphs in the passage for exact key words and verify the fact directly in the text.",
        difficulty=difficulty,
        seed=seed,
        params=params,
    )


@register_generator("english.comprehension_inference")
def gen_comprehension_inference(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    return _gen_comprehension(
        skill_id="english.comprehension_inference",
        skill_tags=("inference", "vocab_in_context", "summary"),
        rule="Read between the lines—use clues from actions, dialogue, and surrounding words to work out feelings, word meanings, or the main idea.",
        difficulty=difficulty,
        seed=seed,
        params=params,
    )
