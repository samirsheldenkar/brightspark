import random
from functools import lru_cache
from typing import Any

import yaml

from app.generators.base import (
    CONTENT_DIR,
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
def _load_passages() -> list[dict[str, Any]]:
    with (CONTENT_DIR / "english" / "passages.yaml").open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return list(data.get("passages", []))


@register_generator("english.synonyms_antonyms")
def gen_synonyms_antonyms(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "english.synonyms_antonyms"
    rule = "A synonym has nearly the same meaning, while an antonym means the opposite—check the word class matches too."

    items = _load_word_banks()["synonyms_antonyms"]
    pool = [it for it in items if it["level"] <= difficulty]
    entry = rng.choice(pool)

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
    pool = [it for it in items if it["level"] <= difficulty]
    entry = rng.choice(pool)

    answer = entry["answer"]
    distractors = [(opt, "homophone_confusion") for opt in entry["options"] if opt != answer]
    options, ans_id = build_text_mcq(rng, answer, distractors, count=len(entry["options"]))

    stem = f"Choose the correct spelling to complete the sentence:\n\n\"{entry['sentence']}\""
    hints = [
        "Read the full sentence and ask what job the missing word does.",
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
        prompt=[TextBlock(content=stem)],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=entry["explanation"],
        rule_summary=rule,
        metadata={"stretch_year": entry["stretch_year"]} if entry.get("stretch_year") else {},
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
    pool = [it for it in items if it["level"] <= difficulty]
    entry = rng.choice(pool)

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
    pool = [it for it in items if it["level"] <= difficulty]
    entry = rng.choice(pool)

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

