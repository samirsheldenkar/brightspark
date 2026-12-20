import random
import re
import string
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
from app.schemas.question import Question, TextBlock

ALPHABET = string.ascii_uppercase
ALPHABET_STRIP = "Alphabet strip: " + " ".join(f"{ch}({i + 1})" for i, ch in enumerate(ALPHABET))

_CODE_WORDS = [
    "CAT", "DOG", "SUN", "MAP", "PEN", "HAT", "CUP", "FOX", "BAT", "BUS",
    "STAR", "LAMP", "FROG", "CAKE", "BOOK", "SHIP", "BIRD", "TREE", "DRUM", "KITE",
    "PLANET", "GARDEN", "CASTLE", "BRIDGE", "MARKET", "SILVER", "ROCKET", "FOREST",
]


@lru_cache(maxsize=1)
def _load_word_puzzles() -> dict[str, Any]:
    with (CONTENT_DIR / "vr" / "word_puzzles.yaml").open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache(maxsize=1)
def _load_hidden_words() -> list[dict[str, Any]]:
    with (CONTENT_DIR / "vr" / "hidden_words.yaml").open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return list(data.get("hidden_words", []))


def verify_hidden_word_spans_boundary(sentence: str, answer: str) -> bool:
    """Verify answer occurs consecutively across the boundary of two adjacent words."""
    tokens = re.findall(r"[A-Za-z]+", sentence.lower())
    target = answer.lower()
    for w1, w2 in zip(tokens, tokens[1:]):
        combined = w1 + w2
        idx = combined.find(target)
        while idx != -1:
            end = idx + len(target)
            if idx < len(w1) < end:
                return True
            idx = combined.find(target, idx + 1)
    return False


@register_generator("vr.odd_one_out")
def gen_vr_odd_one_out(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "vr.odd_one_out"
    rule = "Look for the shared category or meaning that links four of the words together—the remaining word is the odd one out."

    groups = _load_word_puzzles()["odd_one_out_groups"]
    pool = [g for g in groups if g["level"] <= difficulty]
    group = rng.choice(pool)

    in_words = rng.sample(group["words"], 4)
    outlier = rng.choice(group["outliers"])
    distractors = [(w, "surface_link_distractor") for w in in_words]
    options, ans_id = build_text_mcq(rng, outlier, distractors, count=5)

    stem = "Four of the words below share a clear link. Which ONE word is the odd one out?"
    hints = [
        "Try grouping four of the words under one shared category name.",
        rule,
        f"Four of these words are {group['category']}. Which one does not belong?",
    ]
    explanation = f"'{outlier}' is the odd one out because the other four words ({', '.join(in_words)}) are all {group['category']}."

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="vr",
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


@register_generator("vr.compound_words")
def gen_vr_compound_words(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "vr.compound_words"
    rule = "Join one word from the first list directly onto one word from the second list (without changing spellings) to make one real word."

    all_pairs = _load_word_puzzles()["compound_pairs"]
    valid_words = {p["word"].lower() for p in all_pairs}
    pool = [p for p in all_pairs if p["level"] <= difficulty]
    target = rng.choice(pool)

    # Pick 2 distractor left halves and 2 distractor right halves that do NOT form another valid compound
    other_lefts = [p["left"] for p in all_pairs if p["left"] != target["left"]]
    other_rights = [p["right"] for p in all_pairs if p["right"] != target["right"]]
    rng.shuffle(other_lefts)
    rng.shuffle(other_rights)

    chosen_lefts = [target["left"]]
    chosen_rights = [target["right"]]
    for w in other_lefts:
        if w not in chosen_lefts and (w + target["right"]).lower() not in valid_words:
            chosen_lefts.append(w)
        if len(chosen_lefts) == 3:
            break
    for w in other_rights:
        if w not in chosen_rights and all((lf + w).lower() not in valid_words for lf in chosen_lefts):
            chosen_rights.append(w)
        if len(chosen_rights) == 3:
            break

    left_display = list(chosen_lefts)
    right_display = list(chosen_rights)
    rng.shuffle(left_display)
    rng.shuffle(right_display)

    correct_text = f"{target['left']} + {target['right']} ({target['word']})"
    distractors: list[tuple[str, str]] = [
        (f"{target['right']} + {target['left']}", "invalid_compound_order"),
    ]
    for lf in chosen_lefts:
        for rt in chosen_rights:
            if (lf, rt) != (target["left"], target["right"]):
                distractors.append((f"{lf} + {rt}", "surface_link_distractor"))

    options, ans_id = build_text_mcq(rng, correct_text, distractors, count=5)
    stem = (
        f"Pick one word from List 1 and one word from List 2 to make a real compound word:\n"
        f"List 1: ( {', '.join(left_display)} )    List 2: ( {', '.join(right_display)} )"
    )
    hints = [
        "Try pairing each word from List 1 with every word in List 2, always keeping List 1 first.",
        rule,
        f"Start with '{target['left']}' from List 1—which word in List 2 completes a familiar word?",
    ]
    explanation = f"Joining '{target['left']}' + '{target['right']}' forms the compound word '{target['word']}'."

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="vr",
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


@register_generator("vr.hidden_words")
def gen_vr_hidden_words(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "vr.hidden_words"
    rule = "A four-letter word is hidden across the end of one word and the beginning of the very next word—ignore spaces and punctuation."

    items = _load_hidden_words()
    pool = [it for it in items if it["level"] <= difficulty]
    entry = rng.choice(pool)
    sentence = entry["sentence"]
    answer = entry["answer"]

    # Build distractors: other 4-letter real words NOT spanning this sentence
    other_answers = [
        it["answer"]
        for it in items
        if it["answer"] != answer and not verify_hidden_word_spans_boundary(sentence, it["answer"])
    ]
    rng.shuffle(other_answers)

    # Also include 4-letter tokens from inside the sentence as tempting partial_word_match traps
    sentence_4 = [
        t.lower()
        for t in re.findall(r"[A-Za-z]+", sentence)
        if len(t) == 4 and t.lower() != answer.lower()
    ]
    distractors: list[tuple[str, str]] = [(w, "partial_word_match") for w in sentence_4[:2]]
    distractors.extend((w, "partial_word_match") for w in other_answers[:6])

    options, ans_id = build_text_mcq(rng, answer, distractors, count=5)
    stem = (
        f"A four-letter word is hidden spanning the end of one word and the start of the next word in this sentence:\n\n"
        f"\"{sentence}\"\n\nWhich four-letter word is hidden?"
    )

    tokens = re.findall(r"[A-Za-z]+", sentence)
    pair_hint = ""
    for w1, w2 in zip(tokens, tokens[1:]):
        if verify_hidden_word_spans_boundary(f"{w1} {w2}", answer):
            pair_hint = f"Look closely where '{w1}' meets '{w2}'."
            break

    hints = [
        "Scan every gap between two neighbouring words—the hidden word must use letters from both words.",
        rule,
        pair_hint or f"The hidden word starts with the letter '{answer[0]}'.",
    ]
    explanation = f"The word '{answer}' is hidden across two adjacent words in \"{sentence}\"."

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="vr",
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


def _shift_word(word: str, shifts: list[int]) -> str:
    out: list[str] = []
    for i, ch in enumerate(word):
        idx = ALPHABET.index(ch)
        sh = shifts[i % len(shifts)]
        out.append(ALPHABET[(idx + sh) % 26])
    return "".join(out)


@register_generator("vr.letter_codes")
def gen_vr_letter_codes(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "vr.letter_codes"
    rule = "Use the A–Z alphabet strip to count the exact number of steps forward or backward from each letter to its coded letter."

    if difficulty == 1:
        words = [w for w in _CODE_WORDS if len(w) == 3]
        shift = rng.choice([1, 2, -1])
        shifts = [shift]
        rule_desc = f"{'+' if shift > 0 else ''}{shift} for every letter"
    elif difficulty == 2:
        words = [w for w in _CODE_WORDS if len(w) == 4]
        shift = rng.choice([2, 3, -2, -3])
        shifts = [shift]
        rule_desc = f"{'+' if shift > 0 else ''}{shift} for every letter"
    else:
        words = [w for w in _CODE_WORDS if len(w) >= 4]
        s1 = rng.choice([1, 2, 3])
        s2 = rng.choice([-1, -2])
        shifts = [s1, s2]
        rule_desc = f"alternating +{s1}, {s2} along the word"

    example_word, target_word = rng.sample(words, 2)
    example_code = _shift_word(example_word, shifts)
    target_code = _shift_word(target_word, shifts)

    rev_shifts = [-s for s in shifts]
    off_plus = [s + 1 for s in shifts]
    off_minus = [s - 1 for s in shifts]
    same_first = [shifts[0]]

    distractors = [
        (_shift_word(target_word, rev_shifts), "wrong_shift_direction"),
        (_shift_word(target_word, off_plus), "off_by_one_shift"),
        (_shift_word(target_word, off_minus), "off_by_one_shift"),
        (_shift_word(target_word, same_first), "ignored_alternating_rule"),
        (_shift_word(target_word, [shifts[0] + 2]), "off_by_one_shift"),
        (_shift_word(target_word, [shifts[0] - 2]), "off_by_one_shift"),
    ]
    options, ans_id = build_text_mcq(rng, target_code, distractors, count=5)

    stem = f"If the code for {example_word} is {example_code}, what is the code for {target_word}?"
    hints = [
        f"Compare the first letter of {example_word} ({example_word[0]}) with the first letter of {example_code} ({example_code[0]}).",
        rule,
        f"The code shifts each letter by {rule_desc}. So {target_word[0]} becomes {target_code[0]}.",
    ]
    explanation = f"The cipher rule is {rule_desc}. Applying it to {target_word} gives {target_code}."

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="vr",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=ALPHABET_STRIP), TextBlock(content=stem)],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
    )
    validate_question(q)
    return q


@register_generator("vr.number_sequences")
def gen_vr_number_sequences(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "vr.number_sequences"
    rule = "Write down the jump between each pair of neighbours to spot whether the sequence adds, subtracts, doubles, or alternates."

    if difficulty == 1:
        step = rng.choice([2, 3, 4, 5, 6, 7, 8, 9, -3, -4, -5])
        start = rng.randint(25, 50) if step < 0 else rng.randint(2, 20)
        seq = [start + i * step for i in range(6)]
        shown, ans = seq[:5], seq[5]
        desc = f"{'add ' + str(step) if step > 0 else 'subtract ' + str(abs(step))} each time"
        distractors = [
            (str(ans + 1), "off_by_one_shift"),
            (str(ans - 1), "off_by_one_shift"),
            (str(ans + step), "constant_vs_doubling"),
            (str(shown[-1] - step), "wrong_shift_direction"),
            (str(ans + 2), "off_by_one_shift"),
            (str(ans - 2), "off_by_one_shift"),
            (str(ans + 3), "off_by_one_shift"),
        ]
    elif difficulty == 2:
        kind = rng.choice(["growing_diff", "double_plus"])
        if kind == "growing_diff":
            start = rng.randint(2, 12)
            base_diff = rng.randint(2, 5)
            inc = rng.choice([1, 2])
            seq = [start]
            for i in range(5):
                seq.append(seq[-1] + base_diff + i * inc)
            shown, ans = seq[:5], seq[5]
            last_jump = shown[-1] - shown[-2]
            desc = f"the jump increases by {inc} each time (next jump is +{last_jump + inc})"
            distractors = [
                (str(shown[-1] + last_jump), "constant_vs_doubling"),
                (str(ans + 1), "off_by_one_shift"),
                (str(ans - 1), "off_by_one_shift"),
                (str(ans + inc), "constant_vs_doubling"),
                (str(ans - inc), "constant_vs_doubling"),
                (str(ans + 3), "off_by_one_shift"),
                (str(ans - 3), "off_by_one_shift"),
            ]
        else:
            start = rng.randint(2, 6)
            add_c = rng.choice([0, 1, 2])
            seq = [start]
            for _ in range(5):
                seq.append(seq[-1] * 2 + add_c)
            shown, ans = seq[:5], seq[5]
            desc = "double the previous number" + (f" and add {add_c}" if add_c else "")
            last_jump = shown[-1] - shown[-2]
            distractors = [
                (str(shown[-1] + last_jump), "constant_vs_doubling"),
                (str(ans - 1), "off_by_one_shift"),
                (str(ans + 1), "off_by_one_shift"),
                (str(ans + 2), "off_by_one_shift"),
                (str(shown[-1] * 2), "constant_vs_doubling"),
            ]
    else:
        a = rng.randint(3, 8)
        b = rng.choice([-2, -3, -4, 1, 2])
        while b == a:
            b -= 1
        start = rng.randint(10, 22)
        seq = [start]
        for i in range(5):
            seq.append(seq[-1] + (a if i % 2 == 0 else b))
        shown, ans = seq[:5], seq[5]
        b_str = f"+{b}" if b > 0 else str(b)
        desc = f"alternating +{a}, then {b_str}"
        distractors = [
            (str(shown[-1] + b), "ignored_alternating_rule"),
            (str(shown[-1] + (a + b)), "ignored_alternating_rule"),
            (str(ans + 1), "off_by_one_shift"),
            (str(ans - 1), "off_by_one_shift"),
            (str(ans + 2), "off_by_one_shift"),
            (str(ans - 2), "off_by_one_shift"),
            (str(ans + 3), "off_by_one_shift"),
        ]

    options, ans_id = build_text_mcq(rng, str(ans), distractors, count=5)
    stem = f"Find the next number in this sequence:\n\n{', '.join(str(x) for x in shown)},  ?"
    hints = [
        f"Look at the difference between {shown[0]} and {shown[1]}, then {shown[1]} and {shown[2]}.",
        rule,
        f"The pattern is: {desc}. Apply it to {shown[-1]}.",
    ]
    explanation = f"The sequence follows the rule: {desc}. Starting from {shown[-1]}, the next term is {ans}."

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="vr",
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


@register_generator("vr.alphabet_sequences")
def gen_vr_alphabet_sequences(
    difficulty: int, seed: int, params: dict[str, Any] | None = None
) -> Question:
    rng = random.Random(seed)
    skill_id = "vr.alphabet_sequences"
    rule = "Track the first letter and second letter separately along the A–Z strip—each position follows its own regular step."

    if difficulty == 1:
        s1 = rng.choice([1, 2])
        s2 = s1
        start1 = rng.randint(0, 12)
        start2 = start1 + rng.choice([1, 2])
    elif difficulty == 2:
        s1 = rng.choice([2, 3])
        s2 = rng.choice([1, 2, -1])
        start1 = rng.randint(0, 10)
        start2 = rng.randint(8, 18) if s2 < 0 else rng.randint(1, 10)
    else:
        s1 = rng.choice([2, 3, -2])
        s2 = rng.choice([-1, -2, -3, 3])
        if s1 == s2:
            s2 = -s1
        start1 = rng.randint(12, 20) if s1 < 0 else rng.randint(0, 8)
        start2 = rng.randint(16, 25) if s2 < 0 else rng.randint(0, 8)

    pairs = [
        ALPHABET[(start1 + i * s1) % 26] + ALPHABET[(start2 + i * s2) % 26]
        for i in range(5)
    ]
    shown, ans = pairs[:4], pairs[4]

    c1_idx = ALPHABET.index(ans[0])
    c2_idx = ALPHABET.index(ans[1])
    distractors = [
        (ans[0] + ALPHABET[(c2_idx + 1) % 26], "tracked_only_one_letter"),
        (ans[0] + ALPHABET[(c2_idx - 1) % 26], "tracked_only_one_letter"),
        (ALPHABET[(c1_idx + 1) % 26] + ans[1], "off_by_one_shift"),
        (ALPHABET[(c1_idx - 1) % 26] + ans[1], "off_by_one_shift"),
        (
            ALPHABET[(start1 + 4 * s1) % 26] + ALPHABET[(start2 + 4 * s1) % 26],
            "tracked_only_one_letter",
        ),
        (
            ALPHABET[(c1_idx + 2) % 26] + ALPHABET[(c2_idx - 1) % 26],
            "off_by_one_shift",
        ),
    ]
    options, ans_id = build_text_mcq(rng, ans, distractors, count=5)

    s1_txt = f"+{s1}" if s1 > 0 else str(s1)
    s2_txt = f"+{s2}" if s2 > 0 else str(s2)
    stem = f"Find the next pair of letters in this sequence:\n\n{', '.join(shown)},  ?"
    hints = [
        f"Look only at the first letters first: {', '.join(p[0] for p in shown)}.",
        rule,
        f"First letter steps by {s1_txt} (giving {ans[0]}), and second letter steps by {s2_txt}.",
    ]
    explanation = f"The first letter moves {s1_txt} each time ({shown[-1][0]} → {ans[0]}) and the second letter moves {s2_txt} ({shown[-1][1]} → {ans[1]}), giving {ans}."

    q = Question(
        id=deterministic_id(skill_id, difficulty, seed),
        skill_id=skill_id,
        subject="vr",
        year_band="Y4",
        difficulty=difficulty,
        seed=seed,
        interaction="mcq",
        prompt=[TextBlock(content=ALPHABET_STRIP), TextBlock(content=stem)],
        options=options,
        answer=ans_id,
        hints=hints,
        explanation=explanation,
        rule_summary=rule,
    )
    validate_question(q)
    return q
