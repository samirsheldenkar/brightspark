# Architectural Development Specification: BrightSpark 11+ (Phase 1: Year 4 Milestone)

> **Document Purpose:** Self-contained engineering specification for an agentic development platform. **Build target for this milestone is Phase 1 (Year 4 — 24 skills, Learn/Practice/Sprint modes, full Y4–Y6-ready architecture).** Phases 2 (Year 5) and 3 (Year 6) are documented as additive roadmap packs so the database schema, APIs, and UI require zero breaking changes later. Implement all Phase 1 sections in order, verifying against the acceptance criteria in Section 11.

---

## 1. Product Overview & Pedagogical Guardrails

**BrightSpark 11+** is a local-first, self-hosted web application for **UK 11+ grammar and independent school entrance exam preparation** across **Years 4, 5, and 6 (ages 8–11)**, aligned with the **UK Key Stage 2 National Curriculum**, **GL Assessment**, **ISEB Common Pre-Test**, and **Bond / CGP / Atom Learning** progression frameworks across four subjects: **Maths**, **English**, **Verbal Reasoning (VR)**, and **Non-Verbal & Spatial Reasoning (NVR)**.

### Core Architectural Principle: Hybrid Determinism

* **Deterministic Code (`backend/app/generators/`):** Owns all Maths, VR, NVR/Spatial, and curated/procedural English question generation, option deduplication, visual symmetry checks, answer verification, grading, and mastery math. Zero LLM hallucinations on arithmetic, character puzzles, or SVG geometry.
* **Agentic Layer (`backend/app/agents/*.skills.md`):** Owns Socratic tutoring, progressive hints, mistake coaching, and optional dynamic English comprehension passages.
* **Offline-First Graceful Degradation:** The entire learning, practice, sprint, mock, grading, and progressive-hint loop MUST work 100% deterministically **without** an `LLM_API_KEY`. When `LLM_API_KEY` is configured and reachable, `/api/chat` enriches hints and explanations with conversational Socratic tutoring; when unset or unreachable, `/api/chat` falls back transparently to streaming the question's deterministic `hints` and `explanation`.
* **Side-Channel Rendering:** When an agent invokes a generator tool, the backend pushes the verified `Question` JSON (answer stripped, including inline SVGs) **directly to the frontend UI via SSE**, passing only a compact text summary back to the LLM. The LLM must never output raw SVGs or re-type multiple-choice options.

### UK 11+ Year-Band Progression & Calibration

Because UK state grammar (GL Assessment) tests are sat in **early Autumn of Year 6** (September/October) and the ISEB Common Pre-Tests run across **Autumn–Spring of Year 6**, the exam-tested curriculum stops at the **end of Year 5**: GL Maths/English papers are built on KS2 content taught up to the end of Year 5, and ISEB states that its Maths questions follow the National Curriculum *until the end of Year 5*. The separate CEM 11+ paper test has been withdrawn (former CEM areas such as Birmingham, Buckinghamshire and Slough now use GL), so BrightSpark targets **GL** and **ISEB** formats only; "CEM-style" is not a design target.

Consequences for the roadmap:

* **Year 5 is the content-complete milestone.** Every 11+ question type and every curriculum topic that GL/ISEB examine must be available by the end of Phase 2, including all 21 GL VR types and the common spatial types (paper folding, cube nets).
* **Year 6 is an exam-execution milestone.** It adds full mocks, timing and stamina, and a small set of Year 6 curriculum topics for independent-school papers set later in Year 6 (for example January entrance exams). Year 6 content is always labelled stretch for GL preparation.
* **Year 4 must be complete against the Year 4 programme of study** before Year 5 builds on it (see the coverage audit in Section 6.0).

| Year Band | Milestone | Age | Role in 11+ Journey | Active Skill Pool | Target Pacing & Exam Alignment |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Y4`** | **Phase 1 (Built)** + *Phase 1b (Y4 completion pack)* | 8–9 | **Foundation & Runway:** Automatic 12×12 fluency (Year 4 Multiplication Tables Check standard), full Year 4 maths and SPaG programme of study, reading stamina, gentle intro to VR & 2D NVR/Spatial. | **24 skills** shipped (6 per subject) + **8** in Phase 1b → **32** | Untimed **Learn** default (up to 3 tries, then reveal); **Practice**; optional 5m **Sprint** (server-enforced, not pausable); 4–5 options; low-stress coaching. |
| **`Y5`** | *Phase 2 (Roadmap)* | 9–10 | **Content-complete 11+ core:** Year 5 maths (fractions, decimals, percentages, multi-step problems, angles, area/volume, tables & graphs), Y5/6 spelling list, GL spelling & punctuation "Spot the Mistake", cloze, **all 21 GL VR types**, 3×3 matrices, NVR codes, paper folding & cube nets. | **+33 skills** (65 cumulative) | Adds 10m **Sprint** and **Mock** drills; building toward ~60s/q (Maths/English) and ~40s/q (VR/NVR). |
| **`Y6`** | *Phase 3 (Roadmap)* | 10–11 | **Exam Execution & Stretch:** full timed mocks in GL and ISEB formats, Year 6 curriculum stretch (algebra, mean/pie charts, 4-quadrant transformations, circles & nets), figurative devices & active/passive voice, 3D block counting. | **+7 skills** (72 cumulative) | Full **Mock** exam pacing: GL fixed-timer sections (~50q/50m Maths & English, ~80q/50m VR, short timed NVR sections) or ISEB adaptive no-backtrack mode. |

Skill counts per subject are no longer equal by design: maths carries the most curriculum content and GL VR has 21 distinct question types, so packs are sized by coverage, not symmetry.

### Phase 1 Boundary (What Ships Now vs. Later)

* **In Scope for Phase 1 (shipped):** Full backend/frontend/Docker architecture (Y4–Y6 schema-ready), **24 Year 4 skills (6 per subject)** with deterministic generators & curated Y4 content, **Learn / Practice / Sprint (5m)** modes, EMA mastery + 60/25/15 selector, deterministic grading, Socratic SSE tutor with offline fallback, and a token-authenticated Parent Dashboard with visual replay & settings.
* **Phase 1b (Year 4 completion, `year_band = "Y4"`):** 6 maths and 2 English skills that close the Year 4 curriculum gaps found in the Section 6.0 audit, plus the Phase 1 content fixes listed there. No schema or API change: new rows in `skills.yaml` with `year_band: Y4`.
* **Deferred to Phases 2–3 (Additive Content/Generator Packs):** The 33 Year 5 skills and 7 Year 6 skills defined in Sections 6.2–6.5, and **Mock** exam mode. The DB schema, `year_band` filtering, and API routes remain forward-compatible for all three bands from day one.

### Shared Calibration Rules

* **UK Conventions:** British English spelling (`colour`, `metre`, `favourite`, `practise`/`practice`), `£` and `p` currency, metric units (`mm`, `cm`, `m`, `km`, `g`, `kg`, `ml`, `l`), 12-hour and 24-hour clocks.
* **Within-Skill Difficulty Scale (`1–3`):**
  * `1` (Foundation): Single-step rules, core tables, 1 changing NVR attribute, shorter stems.
  * `2` (Core Band): Full band expectations, 2-step problems, 2 changing NVR attributes, closer distractors.
  * `3` (Stretch): Multi-rule combinations, trickier distractors (e.g., mirror decoys in rotation, GL "two odd ones out"), exam-grade complexity.
* **Multiple-Choice Format:** Default to **5 options (`A`–`E`)** for GL-authentic VR, NVR, and English SPaG/Cloze (and **4 or 5 options** for Maths/Comprehension), plus `short_input` and `numeric` where specified in Section 6.
* **Single-Learner Scope (v1):** One local learner profile per deployment with configurable `active_year_band` (`Y4` default, switchable to `Y5`/`Y6` in Home or Parent Dashboard). Multi-child profiles are an explicit non-goal for v1.
* **Curriculum Ceiling Rule:** L1 and L2 of a skill MUST stay within the National Curriculum statutory content for the skill's `year_band` (or earlier years). Content from a later year is allowed only at L3 and MUST be marked with `metadata.stretch_year` (e.g. `"Y5"`) so the parent dashboard can show it as stretch. Content beyond KS2 (for example reverse percentages or parallel-line angle rules) is not allowed in any band.

---

## 2. Tech Stack & Runtime Requirements

| Layer | Technology | Notes |
| :--- | :--- | :--- |
| **Backend** | Python 3.12+, FastAPI (`>=0.115`), Pydantic v2 (`>=2.10`), Uvicorn | Strict Pydantic v2 models; `ORJSONResponse` for hot endpoints. |
| **Database** | SQLite 3 (WAL mode) + SQLModel / SQLAlchemy 2.0 + Alembic | Single-file persistence on Docker volume; Alembic runs `upgrade head` on startup. |
| **LLM Client** | `openai` Python SDK (`AsyncOpenAI`) | Provider-agnostic via `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` (OpenAI, OpenRouter, LiteLLM, local `llama.cpp`/MLX). Optional at runtime (deterministic fallback if unset). |
| **Frontend** | React 19, TypeScript, Vite, React Router v7, Tailwind CSS v4 (`@tailwindcss/vite`) | Use `@import "tailwindcss";` in `src/index.css` (no `tailwind.config.js`). |
| **Packaging** | Docker + Docker Compose | Multi-stage Dockerfile: Vite build served by FastAPI on port `8000` with SPA fallback; includes `sqlite3` CLI for live WAL backups. |

---

## 3. Repository Structure

```text
brightspark-11plus/
├── backend/
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/                # Initial schema migration
│   ├── alembic.ini
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint, CORS, static mount + SPA fallback
│   │   ├── config.py                # Pydantic BaseSettings (env vars)
│   │   ├── db/
│   │   │   ├── database.py          # SQLite WAL engine & session dependency
│   │   │   ├── models.py            # SQLModel ORM tables (Y4–Y6 schema-ready)
│   │   │   └── seed.py              # Idempotent Phase 1 24-skill Y4 graph & default settings seeder
│   │   ├── schemas/
│   │   │   ├── question.py          # Polymorphic Question & ContentBlock models
│   │   │   └── api.py               # Request/response DTOs (sessions, grade, chat, parent)
│   │   ├── generators/
│   │   │   ├── base.py              # @register_generator, seeded RNG, validator, distractor labels
│   │   │   ├── maths.py             # 6 Year 4 Maths generators (Phase 2/3 extend here)
│   │   │   ├── vr.py                # 6 Year 4 GL-aligned VR generators (Phase 2/3 extend here)
│   │   │   ├── nvr/
│   │   │   │   ├── state.py         # ShapeState, symmetry-normalized canonical_key()
│   │   │   │   ├── transforms.py    # Pure 2D transform & rule functions
│   │   │   │   ├── svg_render.py    # Deterministic inline SVG renderer (2D shapes + mirror/rotation)
│   │   │   │   ├── generators.py    # 4 Year 4 2D NVR generators (Series, Odd One Out, 2x2 Matrix, Analogies)
│   │   │   │   └── spatial.py       # 2 Year 4 Spatial generators (Reflection, 2D Rotation; P3 adds Fold/3D)
│   │   │   └── english.py           # 6 Year 4 English generators (curated Y4 passages, SPaG, vocab)
│   │   ├── agents/
│   │   │   ├── orchestrator.py      # Tool-calling loop, SSE side-channel, deterministic offline fallback
│   │   │   ├── tool_schemas.py      # OpenAI function-calling definitions
│   │   │   ├── maths.skills.md
│   │   │   ├── english.skills.md
│   │   │   ├── vr.skills.md
│   │   │   └── nvr.skills.md
│   │   ├── services/
│   │   │   ├── mastery.py           # EMA mastery, hint-credit scaling, spaced repetition
│   │   │   ├── selector.py          # Year-band filtered 60/25/15 adaptive sampler + difficulty mapper
│   │   │   └── grading.py           # Deterministic normalizer & grader (mcq, short_input, numeric)
│   │   └── routers/
│   │       ├── health.py            # GET /api/health, GET /api/skills
│   │       ├── sessions.py          # Session lifecycle, /next, /grade, /end
│   │       ├── chat.py              # POST /api/chat SSE endpoint
│   │       └── parent.py            # PIN-protected analytics, replay, settings & reset
│   ├── content/
│   │   ├── skills.yaml              # 24 Phase 1 Year 4 skills (6 per subject) with generator_key & params
│   │   ├── distractors.yaml         # Shared distractor_tag -> plain-English parent label registry
│   │   ├── vr/
│   │   │   ├── hidden_words.yaml    # 40+ validated Y4 sentences with exact cross-boundary 4-letter words
│   │   │   └── word_puzzles.yaml    # Y4 compound pairs & odd-one-out category banks
│   │   └── english/
│   │       ├── word_banks.yaml      # Y4 synonyms, antonyms, homophones, word classes, apostrophes/punctuation
│   │       └── passages.yaml        # 4–6 curated UK Year 4 passages (150–220 words), 4 tagged questions each
│   ├── tests/
│   │   ├── test_generators.py       # Property tests (24 Phase 1 skills x 200 seeds x 3 levels + NVR symmetry)
│   │   ├── test_mastery.py          # EMA, hint scaling, spaced repetition & 60/25/15 selector tests
│   │   ├── test_grading.py          # MCQ, short_input, numeric normalization & retry idempotency
│   │   └── test_api.py              # Session lifecycle, mocked LLM SSE, offline fallback & parent API
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── types/api.ts             # Mirrors backend Pydantic schemas
│   │   ├── lib/
│   │   │   ├── api.ts               # Typed REST client
│   │   │   └── sse.ts               # Fetch-based SSE parser with AbortController
│   │   ├── components/
│   │   │   ├── blocks/              # TextBlock, PassageBlock (with line numbers), SvgBlock, MatrixBlock
│   │   │   ├── AnswerInput.tsx      # Renders MCQ (A–E), short_input, or numeric input
│   │   │   ├── QuestionStage.tsx    # Main interactive question pane & mode timer
│   │   │   └── TutorDrawer.tsx      # Collapsible Socratic chat pane
│   │   ├── pages/
│   │   │   ├── Home.tsx             # Year-band, mode & subject launcher
│   │   │   ├── Practice.tsx         # Two-pane practice/sprint/mock runner + summary + mistake review
│   │   │   └── ParentDashboard.tsx  # PIN-gated mastery heatmap, mistake list, replay & settings
│   │   └── index.css                # @import "tailwindcss";
│   ├── vite.config.ts
│   └── package.json
├── scripts/
│   └── backup.sh                    # Safe online SQLite WAL backup script
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## 4. Database Schema (SQLite + WAL)

Enable `PRAGMA journal_mode=WAL;` and `PRAGMA foreign_keys=ON;` via SQLAlchemy `connect` event listener on every connection.

### Tables

1. **`learner_settings`** (single-row config, `id = 1`, seeded on startup)
   * `id` (INTEGER PK, default `1`)
   * `active_year_band` (TEXT: `"Y4" | "Y5" | "Y6"`, default `"Y4"`)
   * `exam_board_focus` (TEXT: `"GL" | "ISEB" | "mixed"`, default `"GL"`)
   * `difficulty_cap` (INTEGER: `1 | 2 | 3`, default `3`)
   * `daily_target` (INTEGER, default `15`)
   * `updated_at` (DATETIME)
2. **`skills`**
   * `id` (TEXT PK, e.g., `"maths.fractions_of_amounts"`, `"nvr.series_single"`)
   * `subject` (TEXT: `"maths" | "english" | "vr" | "nvr"`)
   * `category` (TEXT, e.g., `"fractions"`, `"spatial_3d"`, `"codes_ciphers"`)
   * `title` (TEXT — human-readable skill name for UI)
   * `year_band` (TEXT: `"Y4" | "Y5" | "Y6"`)
   * `exam_boards` (TEXT — JSON list, e.g. `["GL", "ISEB"]`)
   * `generator_key` (TEXT — exact key in generator registry)
   * `generator_params_json` (TEXT — JSON object, default `"{}"`)
   * `interaction` (TEXT: `"mcq" | "short_input" | "numeric"`)
   * `rule_summary` (TEXT — child-friendly 1–2 sentence explanation)
3. **`sessions`**
   * `id` (TEXT PK, UUID)
   * `mode` (TEXT: `"learn" | "practice" | "sprint" | "mock"`)
   * `year_band` (TEXT: `"Y4" | "Y5" | "Y6"`)
   * `exam_board` (TEXT: `"GL" | "ISEB" | "mixed"`, default `"GL"`)
   * `subject_filter` (TEXT: `"all" | "maths" | "english" | "vr" | "nvr"`)
   * `target_count` (INTEGER, default `10`)
   * `timer_seconds` (INTEGER, nullable — `300` for Y4 Sprint, `600` for Y5/Y6 Sprint, exam-calibrated for Mock)
   * `started_at` (DATETIME)
   * `ended_at` (DATETIME, nullable)
4. **`pending_questions`** (server-side answer store; guarantees persistence across restarts & grading idempotency)
   * `question_id` (TEXT PK, UUID)
   * `session_id` (TEXT FK -> `sessions.id`)
   * `skill_id` (TEXT FK -> `skills.id`)
   * `question_json` (TEXT — full serialized `Question` including `answer`)
   * `created_at` (DATETIME)
   * `graded_at` (DATETIME, nullable — set on first primary attempt)
5. **`attempts`**
   * `id` (TEXT PK, UUID)
   * `session_id` (TEXT FK -> `sessions.id`)
   * `question_id` (TEXT FK -> `pending_questions.question_id`)
   * `skill_id` (TEXT FK -> `skills.id`)
   * `seed` (INTEGER, nullable — null for LLM-generated English questions)
   * `difficulty` (INTEGER)
   * `year_band` (TEXT: `"Y4" | "Y5" | "Y6"`)
   * `question_snapshot_json` (TEXT — full serialized `Question` at attempt time, including `answer`)
   * `learner_response` (TEXT)
   * `is_correct` (BOOLEAN)
   * `is_retry` (BOOLEAN, default `False` — `True` for subsequent Learn-mode retries; excluded from mastery updates)
   * `distractor_tag` (TEXT, nullable — captured from chosen wrong `Option` or grading rule)
   * `hints_used` (INTEGER, default `0`)
   * `time_ms` (INTEGER)
   * `created_at` (DATETIME)
6. **`skill_mastery`**
   * `skill_id` (TEXT PK FK -> `skills.id`)
   * `mastery_score` (REAL, default `0.30`, clamped `0.0–1.0`)
   * `streak` (INTEGER, default `0`)
   * `attempts_count` (INTEGER, default `0`)
   * `next_review_at` (DATETIME)
   * `updated_at` (DATETIME)
7. **`chat_messages`** (lightweight tutor history scoped to session + question)
   * `id` (TEXT PK, UUID)
   * `session_id` (TEXT FK -> `sessions.id`)
   * `question_id` (TEXT, nullable)
   * `role` (TEXT: `"user" | "assistant"`)
   * `content` (TEXT)
   * `created_at` (DATETIME)

---

## 5. Core Data Contracts (Pydantic v2)

All question payloads across REST and SSE conform to this polymorphic schema (`backend/app/schemas/question.py`):

```python
from typing import Any, Literal, Optional, Union
from pydantic import BaseModel, Field

YearBand = Literal["Y4", "Y5", "Y6"]
Subject = Literal["maths", "english", "vr", "nvr"]
SessionMode = Literal["learn", "practice", "sprint", "mock"]

class TextBlock(BaseModel):
    type: Literal["text"] = "text"
    content: str

class PassageBlock(BaseModel):
    type: Literal["passage"] = "passage"
    title: str
    paragraphs: list[str]
    numbered_lines: bool = True
    highlight_lines: list[int] = Field(default_factory=list)

class SvgBlock(BaseModel):
    type: Literal["svg"] = "svg"
    view_box: str = "0 0 120 120"
    markup: str
    alt_text: str = ""

class MatrixCell(BaseModel):
    row: int
    col: int
    content: Union[TextBlock, SvgBlock, None]  # None renders "?"

class MatrixBlock(BaseModel):
    type: Literal["matrix"] = "matrix"
    rows: int
    cols: int
    cells: list[MatrixCell]

ContentBlock = Union[TextBlock, PassageBlock, SvgBlock, MatrixBlock]

class Option(BaseModel):
    id: str  # "A", "B", "C", "D", "E"
    content: Union[TextBlock, SvgBlock]
    distractor_tag: Optional[str] = None

class Question(BaseModel):
    id: str
    skill_id: str
    subject: Subject
    year_band: YearBand
    difficulty: int = Field(ge=1, le=3)
    seed: Optional[int] = None  # Required for deterministic generators; None for LLM English
    interaction: Literal["mcq", "short_input", "numeric"]
    prompt: list[ContentBlock]
    options: list[Option] = Field(default_factory=list)
    answer: str
    accepted_answers: list[str] = Field(default_factory=list)  # Optional aliases for short_input/numeric
    unit_label: Optional[str] = None  # e.g. "cm", "£", "°" for numeric UI badge
    hints: list[str] = Field(min_length=2)  # [nudge, rule, first_step]
    explanation: str
    rule_summary: str
    metadata: dict[str, Any] = Field(default_factory=dict)  # e.g. passage_id, question_num
```

**Security Rule:** Any `Question` sent to the frontend before grading MUST strip `answer` and `accepted_answers` (`question.model_dump(exclude={"answer", "accepted_answers"})`), while keeping `options[].distractor_tag` stripped as well (`exclude={"answer", "accepted_answers", "options": {"__all__": {"distractor_tag"}}}`). Full payloads live server-side in `pending_questions` and `attempts.question_snapshot_json`.

---

## 6. Deterministic Generator Engine, Curriculum & Invariants

> **Phase Implementation Rule:** Phase 1 implemented the 24 **`Y4` (P1)** rows below (6 per subject). Rows marked **`Y4` (P1b)** complete the Year 4 programme of study and should ship before the Year 5 pack. Rows marked **`Y5` (P2)** and **`Y6` (P3)** are the planned extensions. Every row in every band obeys the Curriculum Ceiling Rule (Section 1).

### 6.0 Curriculum Alignment & Coverage Audit

Reference sources: DfE *National Curriculum in England: mathematics and English programmes of study, key stages 1 and 2* (including English Appendix 1 spelling and Appendix 2 vocabulary, grammar and punctuation); the Year 4 Multiplication Tables Check (all tables to 12 × 12, recall within 6 seconds per item); GL Assessment 11+ familiarisation material and the 21 GL VR question types; the ISEB Common Pre-Test framework (maths to the end of Year 5; English comprehension, missing words, spelling and punctuation; VR; NVR). The audit below reviewed 24 skills × 3 levels × 2 seeds of generated questions plus the content banks.

#### 6.0.1 Year 4 Maths: programme of study vs. Phase 1

| Year 4 statutory area | Phase 1 coverage | Gap / action |
| :--- | :--- | :--- |
| Number & place value (4-digit place value, order/compare, round to 10/100/1,000, negative numbers, Roman numerals to 100) | `place_value_rounding` (rounding, Roman numerals at L2, negatives at L3) | L3 5-digit place value is Year 5 content: tag `stretch_year: Y5`. Counting in 6s, 7s, 9s, 25s and 1,000s is only exercised indirectly by `vr.number_sequences`. |
| Addition & subtraction (formal columnar up to 4 digits, estimation, inverse checks, two-step problems) | Only inside `money_word_problems` | **Gap** → `maths.four_operations` (P1b). |
| Multiplication & division (12 × 12 recall, ×0/×1, factor pairs, 2- and 3-digit × 1-digit written, correspondence problems) | `times_tables_inverse` (recall, inverse, missing factor, 2-digit × 1-digit at L3) | Recall is covered; add a Sprint preset matching the Multiplication Tables Check (25 items, 6s each). Factor pairs, 3-digit × 1-digit and correspondence problems → `maths.four_operations`. |
| Fractions & decimals (equivalent fractions, add/subtract same denominator, fractions of quantities, tenths/hundredths, ÷10 and ÷100, decimal equivalents of ¼, ½, ¾, compare and round decimals) | `fractions_of_amounts` (fractions of quantities only) | **Gap** → `maths.fractions_decimals` (P1b). |
| Measurement (convert units, perimeter of rectilinear shapes, area by counting squares, money, 12/24-hour time, time unit conversion) | `elapsed_time`, `perimeter_area`, `money_word_problems` | Unit conversion is a **gap** → `maths.measures_conversion` (P1b). `perimeter_area` L1 uses length × width, which is Year 5 content: change L1 to area by counting squares on a grid SVG, keep formula-based area and missing sides from area at L3 with `stretch_year: Y5`. |
| Geometry: properties of shapes (classify triangles and quadrilaterals, acute/obtuse angles, order angles, lines of symmetry, complete symmetric figures) | None | **Gap** → `maths.shape_angles_symmetry` (P1b). |
| Geometry: position & direction (first-quadrant coordinates, translations, plot points to complete a polygon) | None (spec previously deferred coordinates to Y5) | **Gap** → `maths.coordinates_translation` (P1b). |
| Statistics (bar charts, pictograms, tables, time graphs; sum and difference problems) | None | **Gap** → `maths.data_handling` (P1b). Data questions are a regular part of GL maths papers. |

#### 6.0.2 Year 4 English: programme of study vs. Phase 1

| Year 3/4 statutory area | Phase 1 coverage | Gap / action |
| :--- | :--- | :--- |
| Vocabulary (synonyms, antonyms) | `synonyms_antonyms` | Bank has only 21 items across 3 levels, so repeats are frequent. Grow to at least 60 items per band. |
| Spelling: homophones | `homophones` | Covered (Y3/4 homophone list; `advice/advise` at L3 is Y5/6 list → `stretch_year: Y5`). |
| Spelling: prefixes, suffixes (`-ation`, `-ous`, `-tion/-sion/-ssion/-cian`), Y3/4 statutory word list | None | **Gap** → `english.spelling_patterns` (P1b). Introduces the GL "Spot the Mistake" format at Year 4 level. |
| Grammar terminology & word classes (including determiner, pronoun, adverbial) | `word_classes` | Covered. |
| Grammar: Standard English verb forms (`we were`, `I did`), expanded noun phrases, conjunctions/adverbs/prepositions for time and cause, present perfect, `a`/`an`, noun vs pronoun for clarity | None | **Gap** → `english.grammar_sentences` (P1b). |
| Punctuation: apostrophes (contraction, singular and plural possession), inverted commas, commas after fronted adverbials | `apostrophes_punctuation` | Covered. Fix: comma-placement distractors are tagged `missing_speech_punctuation`; add a `misplaced_comma` tag. |
| Reading: retrieval, inference, word meaning in context, summarising, prediction, how language and structure shape meaning; fiction, non-fiction and poetry | `comprehension_retrieval`, `comprehension_inference` | Only 5 passages and 20 questions (10 per tag), one non-fiction, no poetry, no `vocab_in_context` tag despite Section 6.3. Retrieval repeats the same item across levels. Expand to at least 8 Year 4 passages (2+ non-fiction, 1+ poem) with at least 6 questions each across `retrieval`, `inference`, `vocab_in_context` and `summary` tags. |

#### 6.0.3 GL Verbal Reasoning: 21 question types vs. roadmap

Publishers letter these types differently (Bond's Type A–U ordering is not GL's), so skills reference the **type name**, not a number. All 21 must be available by the end of Phase 2.

| GL VR question type | BrightSpark skill | Band |
| :--- | :--- | :--- |
| Closest in meaning (one word from each of two groups) | `vr.closest_opposite_meaning` (single-word synonyms already practised in `english.synonyms_antonyms`) | Y5 |
| Opposite in meaning (two groups) | `vr.closest_opposite_meaning` | Y5 |
| Two odd ones out | `vr.odd_one_out` (L3 must use the two-odd-ones-out format; currently not implemented) | Y4 |
| Related words / analogies | `vr.word_analogies` | Y5 |
| Word that completes a pair, word bridge, complete the third pair | `vr.word_patterns` | Y5 |
| Double meanings | `vr.double_meanings` | Y5 |
| Insert a letter | `vr.insert_a_letter` | Y5 |
| Same missing letter (one letter completes four words) | `vr.insert_a_letter` (variant) | Y5 |
| Compound words | `vr.compound_words` | Y4 |
| Move a letter | `vr.move_a_letter` | Y5 |
| Hidden word | `vr.hidden_words` | Y4 |
| Missing three-letter word | `vr.missing_three_letters` | Y5 |
| Letter series | `vr.alphabet_sequences` | Y4 |
| Letter connections (pairs of letters related by a rule) | `vr.letter_connections` | Y5 |
| Letter codes (alphabet shift) | `vr.letter_codes` | Y4 |
| Word–number codes | `vr.letter_number_codes` | Y5 |
| Letters for numbers | `vr.complete_the_sum` (L2) | Y5 |
| Number series | `vr.number_sequences` | Y4 |
| Complete the sum | `vr.complete_the_sum` (L1) | Y5 |
| Related numbers / missing number in brackets | `vr.complete_the_sum` (L3) | Y5 |
| Reading information (logic) | `vr.logic_deduction` | Y5 |

#### 6.0.4 NVR & Spatial question families vs. roadmap

| Family | Skill | Band |
| :--- | :--- | :--- |
| Series | `nvr.series_single` → `nvr.series_multi` | Y4 → Y5 |
| Odd one out | `nvr.odd_one_out` | Y4 |
| Matrices | `nvr.matrix_2x2` → `nvr.matrix_3x3` | Y4 → Y5 |
| Analogies | `nvr.analogies` | Y4 |
| Similarities ("like the first two") | `nvr.like_the_first_two` | Y5 |
| Codes | `nvr.codes` | Y5 |
| Reflection, 2D rotation | `nvr.spatial_reflection`, `nvr.spatial_rotation_2d` | Y4 |
| Hidden shapes | `nvr.hidden_shapes` | Y5 |
| Paper folding & hole punching | `nvr.spatial_paper_folding` | Y5 (moved from Y6: examined before Year 6 teaching) |
| Cube nets | `nvr.spatial_cube_nets` | Y5 (split from the Y6 3D skill) |
| 3D block counting, plans & elevations | `nvr.spatial_3d_blocks` | Y6 |

#### 6.0.5 Phase 1 content defects found in the audit (fix in Phase 1b)

1. **`vr.compound_words` answer-key ambiguity (high).** Distractors are only checked against the 45 pairs in `word_puzzles.yaml`, so real compounds outside the bank appear as "wrong" options. Observed: `class + work` (classwork) marked wrong (L1, seed 4242); `tea + bag` (teabag) marked wrong (L2, seed 11); `horse` + `fly` both shown, so horsefly is a second valid answer. Fix: add a curated `known_compounds` allow-list (several hundred common compounds, including hyphen-free variants) that every left × right pairing in the displayed lists must be checked against, and add a test that only one pairing in the grid forms a known compound.
2. **`vr.odd_one_out` category quality (medium).** The category "UK capital or coastal cities" mixes two rules (London is not coastal; Brighton is not a capital), so the link is not clean. Every category needs one rule that all four words satisfy and the outlier clearly fails. L3 should use GL's "two odd ones out" format as Section 6.4 already specifies.
3. **`english.apostrophes_punctuation` distractor tags (low).** Comma-placement errors are labelled `missing_speech_punctuation`, which gives parents a misleading mistake report. Add and use `misplaced_comma`.
4. **Comprehension pool size (medium).** See 6.0.2; repeats are visible in samples (same retrieval item at L1–L3).
5. **`maths.place_value_rounding` explanation wording (low).** "Because the remainder is 5, it rounds to 4,700" should say the tens digit is 0, so it rounds down.
6. **Ceiling-rule tagging (low).** Add `stretch_year` metadata to the existing above-band items noted in 6.0.1–6.0.2.
### 6.1 Base Harness (`backend/app/generators/base.py`)

* **Generator Signature:** Every generator has signature `(difficulty: int, seed: int, params: dict[str, Any] | None = None) -> Question`, registered via `@register_generator("key")`.
* **Local RNG:** Instantiate `rng = random.Random(seed)` locally; never call module-global `random`.
* **Validator (`validate_question(q)`):**
  1. For `mcq`: `len(q.options) in (4, 5)`, `q.answer` matches **exactly one** `option.id`, and option IDs are sequential `A..D` or `A..E`.
  2. All `options` have **strictly unique rendered payloads**:
     * For `TextBlock`: compare normalized stripped lowercase text.
     * For `SvgBlock`: compare symmetry-normalized canonical visual descriptors (see Section 6.5), never raw un-normalized tuples or raw SVG strings with differing pattern IDs.
  3. For `short_input` / `numeric`: `q.answer.strip()` is non-empty and `q.options == []`.
  4. `len(q.hints) >= 2` (target 3: nudge, rule, first step) and `q.explanation.strip()` is non-empty.
  5. Every non-null `distractor_tag` exists in `content/distractors.yaml`.

### 6.2 Maths Curriculum & Generators (6 P1 + 6 P1b Y4 skills; 26 Full Roadmap — `generators/maths.py`)

Covers the KS2 maths programme of study strands (Number & place value, Four operations, Fractions/decimals/percentages, Ratio, Measurement, Geometry, Statistics, Algebra). GL and ISEB maths test content up to the end of Year 5, so the Y5 pack must complete every strand; Y6 rows are stretch for later independent-school papers.

| Skill ID | Band / Phase | Interaction | Difficulty 1 → 3 Progression |
| :--- | :--- | :--- | :--- |
| `maths.times_tables_inverse` | **`Y4` (P1)** | `numeric` / `mcq` | L1: 2–5×/10× inverse division → L2: full 12×12 → L3: missing factor & 2-digit × 1-digit mental. Sprint preset: Multiplication Tables Check style (25 items, 6s each). |
| `maths.place_value_rounding` | **`Y4` (P1)** | `mcq` (5) | L1: round to 10/100 (≤10,000) → L2: round to 1,000 & Roman numerals to 100 → L3: negative numbers in context & 5-digit place value (`stretch_year: Y5`). |
| `maths.fractions_of_amounts` | **`Y4` (P1)** | `numeric` | Answer-first clean integers. L1: unit fractions → L2: non-unit fractions → L3: remaining fraction / two-step amounts. |
| `maths.elapsed_time` | **`Y4` (P1)** | `mcq` (5) | L1: 12h clock in 5–15m steps → L2: crossing hours / am–pm → L3: 24h timetable multi-leg journeys. |
| `maths.perimeter_area` | **`Y4` (P1)** | `numeric` | Inline SVG labelled in `cm`/`m`. L1: perimeter of rectangles & area by counting squares on a grid → L2: rectilinear perimeter & missing side from perimeter → L3: area by formula, missing side from area, L-shapes (`stretch_year: Y5`). |
| `maths.money_word_problems` | **`Y4` (P1)** | `numeric` | UK `£`/`p` problems. L1: 1-step total/change → L2: 2-step multi-item change → L3: multi-buy & unit-price comparisons. |
| `maths.four_operations` | **`Y4` (P1b)** | `numeric` / `mcq` (5) | L1: column addition/subtraction up to 4 digits, factor pairs → L2: 3-digit × 1-digit written, inverse checks, missing digits in column sums → L3: two-step and correspondence problems (`3 hats × 4 scarves` outfits). |
| `maths.fractions_decimals` | **`Y4` (P1b)** | `mcq` (5) / `numeric` | L1: equivalent fractions (fraction-wall SVG), decimal equivalents of ½, ¼, ¾ → L2: add/subtract same denominator, tenths/hundredths, ÷10 & ÷100 → L3: compare/order 2dp decimals, round 1dp to whole number, money with decimals. |
| `maths.measures_conversion` | **`Y4` (P1b)** | `numeric` | L1: km↔m, m↔cm, cm↔mm, kg↔g, l↔ml with whole numbers → L2: hours↔minutes, minutes↔seconds, weeks↔days, reading scales (SVG) → L3: compare mixed-unit measures and two-step measure problems. |
| `maths.shape_angles_symmetry` | **`Y4` (P1b)** | `mcq` (5) | SVG diagrams. L1: name/classify triangles and quadrilaterals → L2: acute/obtuse/right angles, order angles up to two right angles → L3: lines of symmetry, complete a symmetric figure on a grid. |
| `maths.coordinates_translation` | **`Y4` (P1b)** | `mcq` (5) / `short_input` (`(x, y)`) | First-quadrant SVG grid. L1: read/plot coordinates → L2: translate a point or shape left/right/up/down → L3: find the missing vertex to complete a polygon. |
| `maths.data_handling` | **`Y4` (P1b)** | `numeric` / `mcq` (5) | SVG charts generated from a seeded data table. L1: read a bar chart or pictogram → L2: sum/difference questions, tables → L3: time graphs and two-step comparisons. |
| `maths.place_value_large` | *`Y5` (P2)* | `mcq` (5) | L1: numbers to 1,000,000, digit values → L2: round to 10/100/1,000/10,000/100,000, Roman numerals to 1,000 (years) → L3: negative numbers across zero in context (temperatures, bank balances). |
| `maths.written_methods` | *`Y5` (P2)* | `numeric` | L1: ×/÷ by 10, 100, 1,000 → L2: long multiplication (4-digit × 2-digit), short division with remainders → L3: interpreting remainders in context and multi-step word problems. |
| `maths.special_numbers` | *`Y5` (P2)* | `mcq` (5) | L1: factors, multiples, square numbers → L2: primes to 100, cube numbers, common factors/multiples → L3: order of operations with brackets (`stretch_year: Y6`). No indices beyond squares and cubes. |
| `maths.fraction_operations` | *`Y5` (P2)* | `mcq` (5) / `numeric` | L1: compare and order fractions with related denominators → L2: mixed numbers ↔ improper fractions, add/subtract related denominators → L3: multiply a fraction or mixed number by a whole number. |
| `maths.fdp_percentages` | *`Y5` (P2)* | `mcq` (5) | L1: % as "number of parts per hundred", FDP equivalents (½, ¼, ¾, ⅕, ⅖, ⅘, tenths) → L2: 10%, 25%, 50%, 5% of amounts → L3: percentage discounts in money problems and comparing offers. No reverse percentages (KS3). |
| `maths.decimals_measures` | *`Y5` (P2)* | `numeric` | L1: 3dp place value, round to 1dp/whole → L2: add/subtract decimals in money & measures, convert metric units with decimals (`1.25 km = ? m`) → L3: imperial approximations (inches, pounds, pints) and multi-step measure problems. |
| `maths.angles_measure` | *`Y5` (P2)* | `numeric` | Inline SVG. L1: angles on a straight line (180°) and right angles → L2: angles at a point (360°), reflex angles, multiples of 90° → L3: angle sum of a triangle and isosceles triangles (`stretch_year: Y6`). No parallel-line angle rules (KS3). |
| `maths.area_volume` | *`Y5` (P2)* | `numeric` | L1: area of rectangles by formula, compound rectilinear area → L2: perimeter/area missing sides, cm² ↔ m² comparisons → L3: volume of cuboids by counting cm³ cubes (formula at L3, `stretch_year: Y6`). |
| `maths.ratio_proportion` | *`Y5` (P2)* | `numeric` | Answer-first integers. L1: unitary recipe scaling → L2: scaling by simple fractions and simple rates → L3: share a total in ratio `a:b` (`stretch_year: Y6`). |
| `maths.tables_timetables_graphs` | *`Y5` (P2)* | `numeric` / `mcq` (5) | SVG charts. L1: read line graphs → L2: two-way tables and bus/train timetables → L3: multi-step comparisons across a chart and a table. |
| `maths.algebra_sequences` | *`Y6` (P3)* | `numeric` | L1: 2-step function machines → L2: solve `ax ± b = c` → L3: formula substitution & linear `nth`-term queries. |
| `maths.statistics_averages` | *`Y6` (P3)* | `numeric` | L1: mean & range of 4–5 small integers → L2: pie charts (simple fractions of 360°) → L3: reverse mean ("what 5th score gives mean `M`?"). |
| `maths.position_transformations` | *`Y6` (P3)* | `mcq` (5) / `short_input` | Four-quadrant SVG grid. L1: read/plot in 4 quadrants → L2: translations with negative coordinates → L3: reflections in the axes. |
| `maths.geometry_circles_nets` | *`Y6` (P3)* | `mcq` (5) / `numeric` | L1: parts of a circle (radius, diameter, circumference) → L2: nets of 3D shapes → L3: vertically opposite angles and missing angles in regular polygons. |

### 6.3 English Curriculum & Generators (6 P1 + 2 P1b Y4 skills; 15 Full Roadmap — `generators/english.py`)

Covers GL Assessment & ISEB English (line-numbered reading comprehension, spelling and punctuation "Spot the Mistake", cloze, grammar, vocabulary):

| Skill ID | Band / Phase | Source | Format & Difficulty 1 → 3 Progression |
| :--- | :--- | :--- | :--- |
| `english.synonyms_antonyms` | **`Y4` (P1)** | `word_banks.yaml` | `mcq` (5). Closest/opposite meaning calibrated to Year 4 11+ foundation vocabulary tiers (target 60+ items per band). |
| `english.homophones` | **`Y4` (P1)** | `word_banks.yaml` | `mcq` (4–5). Contextual sentence fill (`their/there/they're`, `where/wear/were`, `to/too/two`, `here/hear`, `practice/practise`). |
| `english.word_classes` | **`Y4` (P1)** | `word_banks.yaml` | `mcq` (5). Identify underlined word class: L1 noun/verb/adj/adv → L2 pronoun/preposition/conjunction → L3 determiner & dual-use words. |
| `english.apostrophes_punctuation` | **`Y4` (P1)** | `word_banks.yaml` | `mcq` (5). Contraction vs singular/plural possession, inverted commas (speech), commas for fronted adverbials. |
| `english.comprehension_retrieval` | **`Y4` (P1)** | `passages.yaml` | `mcq` (5). Line-referenced explicit fact retrieval from curated UK passages (`PassageBlock` with `numbered_lines=True`). |
| `english.comprehension_inference` | **`Y4` (P1)** | `passages.yaml` | `mcq` (5). Character motivation, deduction, vocabulary-in-context and summary/main-idea questions from curated passages. |
| `english.spelling_patterns` | **`Y4` (P1b)** | `word_banks.yaml` | `mcq` (5). L1: choose the correct spelling (Y3/4 statutory word list) → L2: prefixes (`un-`, `dis-`, `mis-`, `in-/il-/im-/ir-`, `re-`, `sub-`, `inter-`, `super-`, `anti-`, `auto-`) and suffixes (`-ation`, `-ly`, `-ous`, `-tion/-sion/-ssion/-cian`) → L3: GL "Spot the Mistake" with Y3/4 words (segments `A–D` + `E` "No mistake"). |
| `english.grammar_sentences` | **`Y4` (P1b)** | `word_banks.yaml` | `mcq` (5). L1: Standard English verb forms (`we were`, `I did`), `a`/`an` → L2: conjunctions, adverbs and prepositions for time and cause; present perfect → L3: expanded noun phrases and choosing noun vs pronoun for clarity. |
| `english.spelling_spot_error` | *`Y5` (P2)* | `word_banks.yaml` | `mcq` (5). GL "Spot the Mistake": sentence split into segments `A–D` + "No mistake", testing the Y5/6 statutory word list, double letters, silent letters, `-cious/-tious`, `-able/-ible`, `-ough`, `ei/ie`. |
| `english.punctuation_spot_error` | *`Y5` (P2)* | `word_banks.yaml` | `mcq` (5). GL punctuation section format: segments `A–D` + "No mistake", covering capital letters, end punctuation, apostrophes, speech punctuation and commas (all KS2 punctuation up to Year 5). |
| `english.cloze_word_choice` | *`Y5` (P2)* | `cloze.yaml` | `mcq` (5). GL-style word-choice cloze paragraph with 5 plausible grammatical/semantic options per gap. L3 adds the ISEB "missing words in sentences" variant. |
| `english.grammar_clauses_tense` | *`Y5` (P2)* | `word_banks.yaml` | `mcq` (5). Subject-verb agreement, tense consistency, perfect forms, relative clauses (`who`, `which`, `whose`, `that`), modal verbs and adverbs of possibility, main vs subordinate clauses. |
| `english.advanced_punctuation` | *`Y5` (P2)* | `word_banks.yaml` | `mcq` (5). L1–L2: brackets, dashes and commas for parenthesis; commas to clarify meaning → L3: colons, semicolons and hyphens (`stretch_year: Y6`). |
| `english.comprehension_devices` | *`Y6` (P3)* | `passages.yaml` | `mcq` (5). Author's craft & figurative language (simile, metaphor, personification, alliteration, onomatopoeia) + combined-option questions (e.g., `A: 1 and 3`). |
| `english.grammar_voice_subjunctive` | *`Y6` (P3)* | `word_banks.yaml` | `mcq` (5). Active vs passive voice, subjunctive mood, formal/informal register, synonyms/antonyms as cohesive devices, and resolving ambiguous phrasing. |

* **Curated Passages (`content/english/passages.yaml`):** Phase 1 shipped 5 Year 4 passages (20 questions). **Phase 1b target: at least 8 Year 4 passages** (150–250 words; at least 2 non-fiction and 1 poem), each with at least 6 tagged questions across `retrieval`, `inference`, `vocab_in_context` and `summary`. **Phase 2 adds at least 10 Year 5 passages** (350–600 words; including at least 2 classic-literature extracts and 2 non-fiction texts, since GL/ISEB papers use longer, line-numbered extracts), adding `author_purpose` and `structure` tags. **Phase 3 adds at least 6 Year 6 passages** (500–800 words) with `devices` tags.
* **Comprehension Delivery Rule:** When `/next` selects a comprehension skill, it picks an unattempted question matching that skill's tag from a passage at or below the session's `year_band`. In an English-only session, consecutive comprehension draws may stay on the same passage (tracking `passage_id` in session state) until its questions for that skill are exhausted, without repeating any question already asked in the session.

### 6.4 Verbal Reasoning Curriculum & Generators (6 P1 Y4 skills; 17 Full Roadmap — `generators/vr.py`)

Covers all **21 GL Assessment VR question types** by the end of Phase 2 (see the mapping in Section 6.0.3). Skills reference GL type names because publishers number the types differently. Every word-based generator MUST verify uniqueness of the correct answer against a curated dictionary allow-list, not just against its own answer bank (see defect 6.0.5-1).

| Skill ID | Band / Phase | GL Type | Format & Deterministic Mechanics |
| :--- | :--- | :--- | :--- |
| `vr.odd_one_out` | **`Y4` (P1)** | Two odd ones out | `mcq` (5). L1–L2: 4 words in a Year 4 category + 1 outlier. L3: GL "find the TWO odd ones out" (combined pair options). Each category has one rule all members satisfy. |
| `vr.compound_words` | **`Y4` (P1)** | Compound words | `mcq` (5). Combine 1 word from Group 1 + 1 from Group 2 to form a valid compound word (`word_puzzles.yaml`); exactly one pairing in the displayed grid may form a known compound. |
| `vr.hidden_words` | **`Y4` (P1)** | Hidden word | `mcq` (5) / `short_input`. Hidden 4-letter word spanning consecutively across the boundary of 2 adjacent words (`hidden_words.yaml`, **40+ programmatically verified Y4 sentences** in Phase 1; expanded to 60+ in P2). |
| `vr.letter_codes` | **`Y4` (P1)** | Letter codes | `mcq` (5). Shift ciphers (`+1/+2/-1` at L1; `+3/-2` at L2; alternating shifts at L3). Always includes an indexed `A(1) B(2) ... Z(26)` reference strip in `prompt`. |
| `vr.number_sequences` | **`Y4` (P1)** | Number series | `mcq` (5) / `numeric`. L1: constant step → L2: doubling / growing differences → L3: alternating `+a/+b` & simple square rules. |
| `vr.alphabet_sequences` | **`Y4` (P1)** | Letter series | `mcq` (5). Letter or letter-pair series (e.g., `AC, EG, IK, ?`) with alphabet strip; independent L/R steps at L2–L3. |
| `vr.closest_opposite_meaning` | *`Y5` (P2)* | Closest / opposite in meaning | `mcq` (5 combined pairs). Two groups of 3 words; pick one from each group that are closest (or most opposite) in meaning. Exactly one valid pair per item, checked against a synonym/antonym allow-list. |
| `vr.word_analogies` | *`Y5` (P2)* | Related words | `mcq` (5). `A is to B as C is to ?` across semantic pairs (part-whole, tool-worker, degree, habitat, antonym). |
| `vr.word_patterns` | *`Y5` (P2)* | Word bridge / complete the third pair | `mcq` (5). L1: word bridge (`note ( ? ) case` → `book`) → L2: complete the third pair by the same letter operation (`ROPE→ROE`, `TRAP→TAP`, `CLOT→?`) → L3: middle word built from letters of the outer words. |
| `vr.double_meanings` | *`Y5` (P2)* | Double meanings | `mcq` (5). Pick the one word that fits both groups or both sentences (`bank`: river / money), curated in `word_puzzles.yaml`. |
| `vr.insert_a_letter` | *`Y5` (P2)* | Insert a letter / same missing letter | `mcq` (5). L1–L2: one letter ends the first word and starts the second in 2 pairs (`FEA(?)AIN` & `CA(?)ED` → `R`) → L3: one letter completes four words. Verified against the dictionary allow-list. |
| `vr.move_a_letter` | *`Y5` (P2)* | Move a letter | `mcq` (5). Move 1 letter from Word 1 into Word 2 to create two new valid words (e.g., `STONE` + `EAR` → move `S` → `TONE` & `SEAR`). |
| `vr.missing_three_letters` | *`Y5` (P2)* | Missing three-letter word | `mcq` (5) / `short_input`. A capitalised word in a sentence has a 3-letter word removed (`The police began to SCH the building` → `EAR`); sentence context must rule out other letter-only fits. |
| `vr.letter_connections` | *`Y5` (P2)* | Letter connections | `mcq` (5). `AB is to CD as PQ is to ?` with alphabet strip; L3 uses mirrored/reversed pair rules. |
| `vr.letter_number_codes` | *`Y5` (P2)* | Word–number codes | `mcq` (5). Classic GL code deduction: 4 words + 3 of their 4-digit codes (unique letter-to-digit cipher); decode or encode a target word. |
| `vr.complete_the_sum` | *`Y5` (P2)* | Complete the sum / letters for numbers / related numbers | `numeric` / `mcq` (5). L1: balanced two-sided sums (`12 + 8 = 5 × ?`) → L2: letters-for-numbers (`A=3, B=7...`, answer as a letter) → L3: bracketed related numbers (`[4 (14) 3]`). |
| `vr.logic_deduction` | *`Y5` (P2)* | Reading information | `mcq` (5). Programmatically generated ordering, age, seating, and timetable constraint puzzles solved via exact permutation solver (guaranteeing a single unique solution). L3 (`Y6` stretch) adds "which statement must be true". |

Year 6 adds no new VR types: Phase 3 work is harder L3 variants, timed mixed sections, and mocks.

### 6.5 Non-Verbal & Spatial Reasoning Curriculum & Engine (6 P1 Y4 skills; 14 Full Roadmap — `generators/nvr/`)

Covers both **2D GL Non-Verbal Reasoning** (`generators.py`) and **GL / ISEB Spatial Reasoning** (`spatial.py`). Paper folding and cube nets move into Year 5 because they appear in papers sat at the start of Year 6.

| Skill ID | Band / Phase | Category | Format & Mechanics |
| :--- | :--- | :--- | :--- |
| `nvr.series_single` | **`Y4` (P1)** | 2D Series | `mcq` (5). `MatrixBlock` (1×4: 3 shapes + `?`), 1 changing attribute at L1–L2 (rotation, fill, count, or dot orbit), 2 at L3 stretch. |
| `nvr.odd_one_out` | **`Y4` (P1)** | 2D Odd One Out | `mcq` (5). 5 SVG figures; 4 share an exact visual invariant (shape, fill, count, orientation), 1 breaks it. |
| `nvr.matrix_2x2` | **`Y4` (P1)** | 2D Matrix | `mcq` (5). `MatrixBlock` (2×2 with bottom-right `?`), 1 row/column rule at L1, 2 rules at L2–L3. |
| `nvr.analogies` | **`Y4` (P1)** | 2D Analogies | `mcq` (5). `A -> B :: C -> ?` transformation (fill inversion, rotation, scaling, count delta, reflection). |
| `nvr.spatial_reflection` | **`Y4` (P1)** | Spatial 2D | `mcq` (5). Asymmetric compound figure next to dotted vertical/horizontal mirror line; distractors include rotations & wrong-axis flips. |
| `nvr.spatial_rotation_2d` | **`Y4` (P1)** | Spatial 2D | `mcq` (5). Asymmetric figure rotated `90°/180°/270°`; distractors MUST include **mirror-flipped decoys** (classic GL/ISEB trap). |
| `nvr.series_multi` | *`Y5` (P2)* | 2D Series | `mcq` (5). `MatrixBlock` (1×5: 4 shapes + `?`), 2 simultaneous rules at L1–L2, 3 at L3. |
| `nvr.matrix_3x3` | *`Y5` (P2)* | 2D Matrix | `mcq` (5). `MatrixBlock` (3×3), independent row/column rules or Latin-square attribute distributions. |
| `nvr.codes` | *`Y5` (P2)* | 2D Codes | `mcq` (5). 3–4 example shapes each labelled with a 2-letter code (letter 1 = attribute A, letter 2 = attribute B); decode target shape. |
| `nvr.like_the_first_two` | *`Y5` (P2)* | 2D Similarities | `mcq` (5). 2 target shapes sharing 2 hidden invariants; pick the 1 matching shape from 5 options. |
| `nvr.hidden_shapes` | *`Y5` (P2)* | 2D Hidden Shapes | `mcq` (5). A simple target outline is embedded (same size and orientation) in exactly one of 5 complex line figures; verified by exact segment-set containment. |
| `nvr.spatial_paper_folding` | *`Y5` (P2)* | Spatial 2D/Fold | `mcq` (5). Square paper folded 1–2 times (H/V/diagonal) with 1–2 punched holes rendered as step SVGs; exact coordinate-reflection unfolding on a 4×4 hole grid. L3 adds "which shows the folded paper" (fold-line view). |
| `nvr.spatial_cube_nets` | *`Y5` (P2)* | Spatial 3D | `mcq` (5). L1: which net folds into a cube → L2: opposite faces → L3: which cube view (with face symbols and orientation) can be made from the net. Exact face-adjacency model. |
| `nvr.spatial_3d_blocks` | *`Y6` (P3)* | Spatial 3D | `mcq` (5) / `numeric`. L1–L2: isometric 3D stacked cube counting (painter's-algorithm SVG from a 3D occupancy grid with gravity-supported hidden cubes) → L3: plan and elevation views of a block model. |
#### Critical NVR Geometry & SVG Invariants

1. **`ShapeState` (`nvr/state.py`):** Fields: `kind` (`triangle | square | circle | arrow | pentagon | l_shape`), `rotation_deg` (`0 | 90 | 180 | 270`), `fill` (`empty | solid | striped | dotted`), `scale` (`0.7 | 1.0`), `count` (`1..4`), `flipped_x` (`bool`), `inner_dot` (`none | top_left | top_right | bottom_right | bottom_left`).
2. **Symmetry-Normalized Visual Key (`ShapeState.visual_canonical_key()`):**
   * Raw tuple equality is **insufficient** because rotating a `circle` or flipping a symmetric `square` produces visually identical SVGs.
   * `visual_canonical_key()` MUST normalize `rotation_deg` and `flipped_x` by each shape's actual visual symmetry group (taking `fill` stripe orientation and `inner_dot` position into account):
     * `circle` (`inner_dot="none"`, non-striped fill): `rotation_deg = 0`, `flipped_x = False`.
     * `square` (`inner_dot="none"`, non-striped fill): `rotation_deg = 0`, `flipped_x = False`; with `striped` fill: `rotation_deg %= 180`, `flipped_x = False`.
     * `triangle` / `pentagon` (`inner_dot="none"`, non-striped fill): `flipped_x = False` when `rotation_deg in (0, 180)` (vertical mirror axis).
   * Rotation rules MUST only sample rotationally asymmetric states (`arrow`, `l_shape`, `triangle`, `pentagon`, or any shape with `inner_dot != "none"`). Reflection rules MUST only sample horizontally asymmetric states (`arrow` at `90°/270°`, `l_shape`, or off-center `inner_dot`).
3. **SVG DOM Isolation (`nvr/svg_render.py`):** Every `<pattern>` or `<clipPath>` ID MUST be namespaced with both `question_id` and `slot_id` (e.g., `id="pat-{qid}-{slot}-striped"`), where `slot` is `"cell-0-1"` or `"opt-A"`, guaranteeing zero DOM collisions across prompt grids and options.

---

## 7. Adaptive Learning Engine, Mastery Math & Grading Rules

### 7.1 Mode Behavior Matrix

| Mode | Phase | Timer | Hints & Tutor Drawer | Grading Feedback | Retries | Mastery Updates |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`learn`** | **P1** | Untimed | Enabled (auto-opens on wrong answer or "Need a hint?") | Instant right/wrong; the correct answer and explanation are revealed after a correct answer or after `MAX_LEARN_ATTEMPTS = 3` tries | Up to 3 attempts per question (retries logged with `is_retry=True`) | First attempt updates mastery & `next_review_at`; UI suppresses harsh streak-break animations. |
| **`practice`** | **P1** | Untimed (quietly tracks `time_ms`) | Enabled on demand; hint level is tracked server-side (`pending_questions.hints_given`) | Instant + explanation | Single attempt | Updates mastery (with hint-credit scaling from the server-side hint count). |
| **`sprint`** | **P1** | `300s` (5m for Y4; `600s` for Y5–Y6), server-enforced deadline, not pausable | Disabled during sprint; available in Mistake Review | Instant right/wrong badge | Single attempt | Updates mastery; answers after the deadline are rejected and the session auto-ends. |
| **`mock`** | *P2* | Exam-calibrated per subject (e.g., GL-style 50q/50m Maths & English, 80q/50m VR, short timed NVR sections; shorter Y5 drills such as 20q/20m) | Disabled during mock; available in Mistake Review | Withheld until session end | Single attempt; no back/skip in ISEB focus | Updates mastery on completion; full score & mistake replay shown at end. |

### 7.2 Mastery EMA & Spaced Repetition (`services/mastery.py`)

Only primary attempts (`is_retry == False`) update `skill_mastery`:

* **Performance Credit (`p`):**
  * Incorrect: `p = 0.0`
  * Correct with `0` hints: `p = 1.0`
  * Correct with `1` hint: `p = 0.75`
  * Correct with `2+` hints: `p = 0.50`
* **EMA Update (`alpha = 0.25`):**
  * `mastery_score = clamp(0.75 * old_score + 0.25 * p, 0.0, 1.0)`
  * `attempts_count += 1`
* **Spaced Repetition Schedule:**
  * If `is_correct` (and `hints_used <= 1`): `streak += 1`; interval = `{1: 1d, 2: 3d, 3: 7d}` else `14d` for `streak >= 4`.
  * If `is_correct` with `hints_used >= 2`: keep `streak` unchanged (min `1`), set `next_review_at = now + 1d`.
  * If incorrect: `streak = 0`, `next_review_at = now + 1d`.

### 7.3 Adaptive 60/25/15 Skill Selector & Difficulty Mapping (`services/selector.py`)

1. **Eligible Pool:** Filter `skills` by `subject_filter` and cumulative `year_band` (`Y4` → `{Y4}`, `Y5` → `{Y4, Y5}`, `Y6` → `{Y4, Y5, Y6}`). Exclude the immediately preceding `skill_id` in the session if pool size > 1.
2. **Three Buckets (weighted draw 60% / 25% / 15%, spilling over cleanly if a bucket is empty):**
   * **60% Due / Weak:** `attempts_count > 0` and (`next_review_at <= now` OR `mastery_score < 0.55`), prioritising lowest `mastery_score` then oldest `next_review_at`.
   * **25% Active / Unseen:** `attempts_count == 0` OR `0.55 <= mastery_score < 0.80` (for `Y5`/`Y6`, weight current-band unseen skills 2× over earlier-band unseen skills).
   * **15% Retention / Stretch:** `mastery_score >= 0.80` (prevents skill decay and pushes difficulty to L3).
3. **Difficulty Selection (`1–3`):**
   * Unseen (`attempts_count == 0`): `difficulty = 1`
   * `mastery_score < 0.45`: `difficulty = 1`
   * `0.45 <= mastery_score <= 0.75`: `difficulty = 2`
   * `mastery_score > 0.75`: `difficulty = 3`
   * Clamp by `learner_settings.difficulty_cap`.

### 7.4 Deterministic Grading Normalization (`services/grading.py`)

* **`mcq`:** Uppercase + strip whitespace; exact match against `question.answer` (`"A"`–`"E"`). Capture `distractor_tag` from the matching wrong `Option`.
* **`short_input`:** Strip whitespace, collapse internal spaces, lowercase, strip trailing punctuation; match against `question.answer` or any entry in `question.accepted_answers`.
* **`numeric`:** Strip whitespace, commas, and known unit suffixes/prefixes (`£`, `p`, `cm`, `m`, `kg`, `g`, `ml`, `l`, `%`, `°`, `cm²`). Parse as `Decimal` (or fraction `a/b`) and compare numerically (`1.5 == 1.50`). For money questions, support exact equivalence between `£1.50` and `150p` when unit prefix/suffix is supplied.
* **Idempotency:** Look up `pending_questions` by `question_id`. If `graded_at` is already set:
  * In `learn` mode: allow re-grading as `is_retry=True` up to `MAX_LEARN_ATTEMPTS = 3` total attempts (without modifying `skill_mastery`). The correct answer and explanation are withheld until the learner is correct or the attempts are used up; further submissions return `409 Conflict`.
  * After a session has ended (or a Sprint deadline has passed), grading returns `409 Conflict`.
  * In `practice`/`sprint`/`mock`: return `409 Conflict` (or idempotently return the stored first attempt result).

---

## 8. Agentic Orchestration, `skills.md` & SSE Protocol

### 8.1 `skills.md` Files (`backend/app/agents/`)

Create four concise Markdown files (`maths.skills.md`, `english.skills.md`, `vr.skills.md`, `nvr.skills.md`). Each defines:

1. **Persona:** Warm, encouraging UK 11+ tutor calibrated to the session's `year_band` (`Y4`/`Y5`/`Y6`); max 2–3 short sentences per turn.
2. **Hard Constraints:**
   * Maths/VR/NVR agents: *"NEVER invent questions in plain text or output raw SVG. Always call a `generate_*` tool. Never reveal the final answer on Hint 1 or Hint 2."*
   * English agent: Calls `generate_english_*` tools or, when explicitly requested via `action="generate_english"`, generates a fresh passage + question via strict Pydantic structured output (`seed=None`), cached in `pending_questions` and emitted over the `question` SSE channel.
3. **Socratic Hint Ladder:**
   * **Hint 1:** Direct attention to the key clue/feature (e.g., "Look at the inner dot in each box—which corner does it move to next?").
   * **Hint 2:** Explain the underlying rule using `rule_summary`.
   * **Hint 3:** Walk through the first concrete step together, referencing `distractor_tag` if the learner already submitted a wrong guess.

### 8.2 `POST /api/chat` Contract & Side-Channel SSE

**Request Body (`ChatRequest`):**

```json
{
  "session_id": "uuid",
  "question_id": "uuid-or-null",
  "action": "hint | explain_mistake | freeform | generate_english",
  "hint_level": 1,
  "message": "optional learner message"
}
```

* The backend resolves the active `Question` from `pending_questions` (or latest `attempts` row for mistake review), picks the matching `*.skills.md` persona by `question.subject` (or `session.subject_filter`), loads recent `chat_messages` for `(session_id, question_id)`, and persists the new user + assistant turns.

**Response (`StreamingResponse`, `media_type="text/event-stream"`):**

* `event: question` → `data: <sanitized Question JSON>` (emitted immediately whenever a generator tool runs)
* `event: tutor_token` → `data: {"delta": "..."}`
* `event: error` → `data: {"message": "...", "fallback_used": true|false}`
* `event: done` → `data: {"source": "llm" | "deterministic_fallback"}`

**Deterministic Offline Fallback:** If `LLM_API_KEY` is empty or the `AsyncOpenAI` call raises a connection/auth/timeout error:
* For `action == "hint"`: stream `question.hints[min(hint_level - 1, len(question.hints) - 1)]` as `tutor_token` chunks, then `done` with `{"source": "deterministic_fallback"}`.
* For `action == "explain_mistake"`: stream `question.explanation` (+ distractor plain-English label if present).
* For `action == "freeform"`: stream `question.rule_summary` with a friendly note that live AI chat requires an API key in `.env`.

---

## 9. API Specification

| Method & Path | Purpose |
| :--- | :--- |
| `GET /api/health` | Health check, DB connectivity, and `llm_configured: bool`. |
| `GET /api/skills` | List seeded skills (24 Year 4 skills in Phase 1; supports `?year_band=Y4|Y5|Y6&subject=...`) with current `skill_mastery`. |
| `GET /api/settings` | Return current `learner_settings` (`active_year_band`, `exam_board_focus`, `difficulty_cap`, `daily_target`). |
| `POST /api/sessions` | Create a session (`mode`, `year_band`, `subject_filter`, `target_count`, optional `exam_board`). Returns `SessionResponse`. |
| `GET /api/sessions/{id}` | Fetch session state, progress count, remaining time, and completed attempts (for refresh recovery & Session Summary). |
| `GET /api/sessions/{id}/next` | Adaptive 60/25/15 selector returns next verified, sanitized `Question` directly without LLM latency (persists in `pending_questions`). |
| `POST /api/sessions/{id}/grade` | Deterministic grading: accepts `{question_id, response, hints_used, time_ms}`. Saves `attempts` snapshot, updates `skill_mastery`, returns `{is_correct, is_retry, correct_answer, explanation, distractor_tag, distractor_label, updated_mastery}` (in `mock` mode, omits `correct_answer`/`explanation` until session end). |
| `POST /api/sessions/{id}/end` | Mark session completed (`ended_at = now`) and return full session summary + missed attempts for review. |
| `POST /api/chat` | SSE endpoint for Socratic hints, mistake coaching, and agent-led English turns (with deterministic offline fallback). |
| `POST /api/parent/verify` | Verify the `X-Parent-Pin` header and return a short-lived opaque parent token (`{verified, token, expires_in}`, 8h TTL, held in memory). 5 wrong PINs from one client trigger a 15-minute lockout (`429`). All other `/api/parent/*` routes require `Authorization: Bearer <token>`. |
| `POST /api/parent/logout` | Revoke the current parent token. |
| `GET /api/parent/overview` | PIN-gated: mastery heatmap grouped by subject & year band, top 5 recurring plain-English mistakes (14-day window via `distractors.yaml`), pacing stats (avg `time_ms` by subject), recent sessions. |
| `GET /api/parent/attempts/{id}` | PIN-gated: returns exact `question_snapshot_json` + learner response + distractor label for visual mistake replay. |
| `PATCH /api/parent/settings` | PIN-gated: update `active_year_band`, `exam_board_focus`, `difficulty_cap`, `daily_target`. |
| `POST /api/parent/reset` | PIN-gated: reset mastery for a specific `skill_id` or all skills (`{"scope": "skill" | "all", "skill_id": "..."}`). |

---

## 10. Frontend UI/UX Specification

* **Tablet-First, Child-Friendly Design:** Minimum `48px` tap targets, generous spacing, readable sans-serif typography (`16–18px` body), high-contrast SVG strokes (`#1e293b`), calm pastel-neutral palette.
* **Home (`/`):**
  * Year-band selector pill showing **Year 4** (active in Phase 1) alongside **Year 5** and **Year 6** marked *"Coming Soon"* until Phases 2–3 skill packs are seeded.
  * Mode selector (**Learn**, **Practice**, **Sprint 5m**; **Mock** badged *"Phase 2"*).
  * Subject filter (**All**, **Maths**, **English**, **VR**, **NVR & Spatial**).
  * Subtle lock icon to open **Parent Dashboard**.
* **Practice Runner (`/practice/:sessionId`):**
  * **Main Stage (70% desktop / top on tablet):**
    * Polymorphic `<BlockRenderer>`: `TextBlock`, `PassageBlock` (scrollable with visible line numbers and `highlight_lines` shading), `SvgBlock` (responsive `max-w` container), and `MatrixBlock` (clean CSS Grid supporting 1×4, 1×5, 2×2, 3×3).
    * `<AnswerInput>`: renders large `A`–`D` / `A`–`E` option cards for `mcq`, clean text box for `short_input`, or numeric input with `unit_label` badge for `numeric`.
    * **"Need a hint?"** button (hidden in Sprint/Mock), mode timer (server-enforced, not pausable, in Sprint), and instant deterministic grading feedback (deferred in Mock).
  * **Tutor Drawer (30% desktop / slide-over on tablet):** Quiet by default; auto-opens on wrong answers in Learn mode or when **"Need a hint?"** is tapped. Streams from `/api/chat` via `lib/sse.ts` with `AbortController` cancellation whenever the learner advances to the next question.
  * **Session Summary & Mistake Review:** Score, average time per question, skills practiced, and a **"Review Mistakes"** walkthrough reusing `<BlockRenderer>` + Tutor Drawer.
* **Parent Dashboard (`/parent`):**
  * PIN gate backed by `PARENT_PIN` (required; the server refuses to start with a missing, default or trivially weak PIN). The PIN is exchanged once for a parent token; only the token is kept in `sessionStorage`, never the PIN.
  * Settings bar to view/switch active Year Band (`Y4` active in Phase 1; `Y5`/`Y6` locked until Phases 2–3 packs are seeded), Exam Board Focus (`GL`/`ISEB`/`mixed`), Difficulty Cap, and reset progress.
  * Subject- & year-band-grouped mastery bars + next review dates + average pacing per subject.
  * Plain-English recurring mistake list (resolved from `distractors.yaml`).
  * Clickable attempt history rendering the exact saved `question_snapshot_json` (including NVR SVGs and highlighted comprehension passages).
* **FastAPI Static + SPA Routing:** Mount compiled Vite assets from `frontend/dist`, with a catch-all `GET /{full_path:path}` handler (excluding `/api/*`) serving `index.html` so direct loads and browser refreshes on `/practice/:id` or `/parent` never 404.

---

## 11. Testing & Acceptance Criteria (Phase 1: Year 4 Milestone)

The Phase 1 build is complete only when all of the following pass:

1. **Generator Property & Symmetry Tests (`pytest tests/test_generators.py`):**
   * All **24 Phase 1 Year 4 skills** run across **200 random seeds × 3 difficulty levels** (14,400 generated questions) with zero `validate_question` errors, zero duplicate options, valid `distractor_tag`s, and 100% deterministic replay for identical seeds.
   * Dedicated NVR symmetry test verifying `visual_canonical_key()` catches visually identical rotated circles / flipped symmetric squares and that no NVR option set contains visually indistinguishable SVGs (including verifying mirror-flip decoys in `nvr.spatial_rotation_2d`).
2. **SVG DOM Isolation:** NVR options and matrix cells rendered side-by-side in the browser have unique `<pattern id="...">` attributes per `question_id + slot` with zero ID collisions.
3. **Mastery, Selector & Grading Tests (`pytest tests/test_mastery.py tests/test_grading.py`):**
   * EMA updates respect hint-credit scaling (`1.0 / 0.75 / 0.50 / 0.0`) and spaced repetition intervals (`1d -> 3d -> 7d -> 14d`; reset to `1d` on miss).
   * 60/25/15 selector respects `year_band` filtering (24 `Y4` skills in Phase 1, forward-tested with mock `Y5`/`Y6` fixture rows for cumulative filtering) and `difficulty_cap`.
   * Grading normalizer handles `mcq`, `short_input`, `numeric` (units, decimals, `£`/`p` equivalence), and Learn-mode retry idempotency.
4. **API, Mocked LLM & Offline Fallback Tests (`pytest tests/test_api.py`):**
   * Full session lifecycle (`POST` → `GET` → `/next` → `/grade` → `/end`) across Learn, Practice, and Sprint modes.
   * `POST /api/chat` tested with a **mocked `AsyncOpenAI`** client (verifying side-channel `question` + `tutor_token` + `done` SSE events) **and** with `LLM_API_KEY=""` (verifying deterministic hint fallback without errors).
   * PIN-protected `/api/parent/*` endpoints reject invalid PINs (`401`) and return valid overview, settings update, reset, and visual snapshot replay with the correct PIN.
5. **End-to-End Verification:** Starting a Year 4 session, answering Maths (`numeric` + SVG perimeter/area), English (line-numbered comprehension + SPaG), VR (hidden words + letter codes with alphabet strip), and NVR/Spatial SVG questions, triggering a streamed hint via `/api/chat`, and replaying a missed NVR SVG question in `/parent` (including hard-refreshing `/parent` and `/practice/:id`) all work cleanly with zero console or server errors.

### 11.1 Roadmap Pack Acceptance (Phases 1b, 2 and 3)

Each content pack is complete only when:

1. Every new skill passes the same 200 seeds × 3 levels property test as Phase 1, with all prior skills still passing.
2. **Answer uniqueness:** word-based VR and English generators are tested against the curated dictionary allow-list so that no displayed distractor is also a valid answer (regression test for defect 6.0.5-1).
3. **Curriculum ceiling:** a test asserts that L1/L2 items carry no `stretch_year` and that every L3 item above the skill's band carries one; no item uses beyond-KS2 content.
4. **Coverage:** a test asserts that the seeded skills for a band cover every row of the Section 6.0 tables marked for that band (all 21 GL VR types by the end of Phase 2).
5. **Content volume:** passage and word-bank minimums in Sections 6.0.2 and 6.3 are met, and a 30-question single-skill session repeats no item at any difficulty.

---

## 12. Deployment & Environment

### `.env.example`

```env
# Optional: leave LLM_API_KEY empty to run in 100% deterministic offline mode
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=
LLM_MODEL=gpt-4o-mini
DATABASE_URL=sqlite:////data/brightspark.db
# Required: choose a non-trivial PIN (the app refuses to start with 1234 or other weak PINs)
PARENT_PIN=
```

### Docker Compose & Backup

* Multi-stage `Dockerfile`: Node 22 stage builds `frontend/dist`; Python 3.12-slim runtime installs backend dependencies + `sqlite3` CLI, runs `alembic upgrade head`, seeds the Phase 1 24-skill Year 4 graph idempotently, and launches `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
* `docker-compose.yml`: Single service `brightspark` publishing port `8000` on `127.0.0.1` only (LAN exposure is an explicit opt-in), mounting `./data:/data` for persistent SQLite WAL storage and `./data/backups:/data/backups`.
* `scripts/backup.sh`: Uses `sqlite3 /data/brightspark.db ".backup '/data/backups/brightspark_$(date +%F).db'"` for safe online WAL backups without stopping the server.
