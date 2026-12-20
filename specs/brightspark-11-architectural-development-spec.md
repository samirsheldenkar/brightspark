# Architectural Development Specification: BrightSpark 11+ (Year 4)

> **Document Purpose:** Self-contained engineering specification for an agentic development platform. Implement all sections in order, verifying each phase against the acceptance criteria in Section 10.

---

## 1. Product Overview & Pedagogical Guardrails

**BrightSpark 11+** is a local-first, self-hosted web application for **UK Year 4 (ages 8–9)** 11+ exam preparation across four subjects: **Maths**, **English**, **Verbal Reasoning (VR)**, and **Non-Verbal Reasoning (NVR)**.

### Core Architectural Principle: Hybrid Determinism

* **Deterministic Code (`backend/generators/`):** Owns all Maths, VR, and NVR question generation, option deduplication, answer verification, grading, and mastery math. Zero LLM hallucinations on arithmetic, character puzzles, or SVG geometry.
* **Agentic Layer (`backend/agents/*.skills.md`):** Owns Socratic tutoring, progressive hints, encouragement, and dynamic Year 4 English comprehension passages.
* **Side-Channel Rendering:** When an agent calls a generator tool, the backend pushes the verified `Question` JSON (including inline SVGs) **directly to the frontend UI via SSE**, passing only a compact text summary back to the LLM. The LLM must never output raw SVGs or re-type multiple-choice options.

### Year 4 Calibration Rules

* **UK Conventions:** British English spelling (`colour`, `metre`, `favourite`), `£` and `p` currency, metric units (`cm`, `m`, `kg`, `ml`), 12-hour/24-hour clocks.
* **Difficulty Scale (`1–3` for Year 4):**
  * `1` (Foundation): Single-step rules, 2–5×/10× tables, 1 changing NVR attribute.
  * `2` (Core Year 4): Full 12×12 tables, 2-step word problems, 2 changing NVR attributes.
  * `3` (Stretch / Early Year 5): Multi-rule combinations, 3×3 NVR matrices, alternating sequences.
* **Low-Stress UX:** Default to untimed **Learn** mode with progressive hints and zero streak penalty. **Sprint** mode is strictly optional and pausable.

---

## 2. Tech Stack & Runtime Requirements

| Layer | Technology | Notes |
| :--- | :--- | :--- |
| **Backend** | Python 3.12+, FastAPI (`>=0.128`), Pydantic v2 (`>=2.14.2`), Uvicorn | Strict Pydantic v2 models; `ORJSONResponse` for hot endpoints. |
| **Database** | SQLite 3 (WAL mode) + SQLModel / SQLAlchemy 2.0 + Alembic | Single-file persistence mounted on a Docker volume. |
| **LLM Client** | `openai` Python SDK (`AsyncOpenAI`) | Provider-agnostic via `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` (supports OpenAI, OpenRouter, LiteLLM, or local `llama.cpp`/MLX). |
| **Frontend** | React 19, TypeScript, Vite, Tailwind CSS v4 (`@tailwindcss/vite`) | Use `@import "tailwindcss";` in `src/index.css` (no `tailwind.config.js`). |
| **Packaging** | Docker + Docker Compose | Multi-stage Dockerfile: Vite build served as static assets by FastAPI on port `8000`. |

---

## 3. Repository Structure

```text
brightspark-11plus/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint, CORS, static mount
│   │   ├── config.py                # Pydantic BaseSettings (env vars)
│   │   ├── db/
│   │   │   ├── database.py          # SQLite WAL engine & session dependency
│   │   │   ├── models.py            # SQLModel ORM tables
│   │   │   └── seed.py              # Idempotent Year 4 skill graph seeder
│   │   ├── schemas/
│   │   │   ├── question.py          # Polymorphic Question & ContentBlock models
│   │   │   └── api.py               # Request/response DTOs
│   │   ├── generators/
│   │   │   ├── base.py              # @register_generator, seeded RNG, validator
│   │   │   ├── maths.py             # 6 Year 4 Maths generators
│   │   │   ├── vr.py                # 5 Year 4 VR generators
│   │   │   ├── nvr/
│   │   │   │   ├── state.py         # ShapeState dataclass & canonical hash
│   │   │   │   ├── transforms.py    # Pure transform functions
│   │   │   │   ├── svg_render.py    # Deterministic inline SVG renderer
│   │   │   │   └── generators.py    # Series, 2x2/3x3 Matrix, Odd One Out
│   │   │   └── english.py           # Hybrid SPaG/vocab + curated passages
│   │   ├── agents/
│   │   │   ├── orchestrator.py      # Tool-calling loop + SSE side-channel
│   │   │   ├── tool_schemas.py      # OpenAI function-calling definitions
│   │   │   ├── maths.skills.md
│   │   │   ├── english.skills.md
│   │   │   ├── vr.skills.md
│   │   │   └── nvr.skills.md
│   │   ├── services/
│   │   │   ├── mastery.py           # EMA mastery + spaced repetition
│   │   │   └── selector.py          # 60/25/15 adaptive skill sampler
│   │   └── routers/
│   │       ├── sessions.py          # Session lifecycle & deterministic grading
│   │       ├── chat.py              # POST /api/chat SSE endpoint
│   │       └── parent.py            # PIN-protected analytics & replay
│   ├── content/
│   │   ├── skills.yaml              # 28 Year 4 skills (7 per subject)
│   │   └── english/
│   │       ├── word_banks.yaml      # Synonyms, antonyms, homophones, SPaG
│   │       └── passages.yaml        # 6–10 curated UK Year 4 passages
│   ├── tests/
│   │   ├── test_generators.py       # Property tests (200 seeds x 3 levels)
│   │   ├── test_mastery.py          # EMA & spaced repetition unit tests
│   │   └── test_api.py              # Session, grading & SSE integration tests
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── types/api.ts             # Mirrors backend Pydantic schemas
│   │   ├── lib/sse.ts               # Fetch-based SSE parser (question + tutor_token)
│   │   ├── components/
│   │   │   ├── blocks/              # TextBlock, PassageBlock, SvgBlock, MatrixBlock
│   │   │   ├── QuestionStage.tsx    # Main interactive question pane
│   │   │   └── TutorDrawer.tsx      # Collapsible Socratic chat pane
│   │   ├── pages/
│   │   │   ├── Home.tsx             # Mode & subject launcher
│   │   │   ├── Practice.tsx         # Two-pane practice runner
│   │   │   └── ParentDashboard.tsx  # PIN-gated mastery heatmap & replay
│   │   └── index.css                # @import "tailwindcss";
│   ├── vite.config.ts
│   └── package.json
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## 4. Database Schema (SQLite + WAL)

Enable `PRAGMA journal_mode=WAL;` and `PRAGMA foreign_keys=ON;` on connection init.

### Tables

1. **`skills`**
   * `id` (TEXT PK, e.g., `"maths.fractions_of_amounts"`, `"nvr.series_rotation"`)
   * `subject` (TEXT: `"maths" | "english" | "vr" | "nvr"`)
   * `category` (TEXT, e.g., `"fractions"`, `"codes_ciphers"`)
   * `year_band` (TEXT, default `"Y4"`)
   * `generator_key` (TEXT, nullable for pure LLM English tasks)
   * `rule_summary` (TEXT — child-friendly 1–2 sentence explanation)
2. **`sessions`**
   * `id` (TEXT PK, UUID)
   * `mode` (TEXT: `"learn" | "practice" | "sprint"`)
   * `subject_filter` (TEXT: `"all" | "maths" | "english" | "vr" | "nvr"`)
   * `target_count` (INTEGER, default `10`)
   * `timer_seconds` (INTEGER, nullable — `300` for Sprint)
   * `started_at` (DATETIME), `ended_at` (DATETIME, nullable)
3. **`attempts`**
   * `id` (TEXT PK, UUID)
   * `session_id` (TEXT FK -> `sessions.id`)
   * `skill_id` (TEXT FK -> `skills.id`)
   * `seed` (INTEGER, nullable)
   * `difficulty` (INTEGER)
   * `question_snapshot_json` (TEXT — full serialized `Question` at attempt time, including `answer`)
   * `learner_response` (TEXT)
   * `is_correct` (BOOLEAN)
   * `distractor_tag` (TEXT, nullable — captured from chosen wrong `Option`)
   * `hints_used` (INTEGER, default `0`)
   * `time_ms` (INTEGER)
   * `created_at` (DATETIME)
4. **`skill_mastery`**
   * `skill_id` (TEXT PK FK -> `skills.id`)
   * `mastery_score` (REAL, default `0.3`, clamped `0.0–1.0`)
   * `streak` (INTEGER, default `0`)
   * `attempts_count` (INTEGER, default `0`)
   * `next_review_at` (DATETIME)
   * `updated_at` (DATETIME)

---

## 5. Core Data Contracts (Pydantic v2)

All question payloads across REST and SSE must conform to this polymorphic schema:

```python
from typing import Literal, Union, Optional
from pydantic import BaseModel, Field

class TextBlock(BaseModel):
    type: Literal["text"] = "text"
    content: str

class PassageBlock(BaseModel):
    type: Literal["passage"] = "passage"
    title: str
    paragraphs: list[str]
    highlight_lines: list[int] = Field(default_factory=list)

class SvgBlock(BaseModel):
    type: Literal["svg"] = "svg"
    view_box: str = "0 0 120 120"
    markup: str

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
    id: str  # "A", "B", "C", "D" (or "E")
    content: Union[TextBlock, SvgBlock]
    distractor_tag: Optional[str] = None

class Question(BaseModel):
    id: str
    skill_id: str
    subject: Literal["maths", "english", "vr", "nvr"]
    difficulty: int = Field(ge=1, le=3)
    seed: int
    interaction: Literal["mcq", "short_input", "numeric"]
    prompt: list[ContentBlock]
    options: list[Option] = Field(default_factory=list)
    answer: str
    hints: list[str] = Field(default_factory=list)  # [nudge, rule, first_step]
    explanation: str
    rule_summary: str
```

**Security Rule:** Any payload sent to the frontend before grading MUST strip `answer` (`question.model_dump(exclude={"answer"})`). Store the active `Question` server-side (in SQLite `pending_questions` or signed in-memory cache keyed by `question.id`) for deterministic grading.

---

## 6. Deterministic Generator Engine & Invariants

### 6.1 Base Harness (`generators/base.py`)

* Every generator has signature `(difficulty: int, seed: int) -> Question`.
* Instantiate `rng = random.Random(seed)` locally; never call global `random`.
* **Validator (`validate_question(q)`):**
  1. `q.answer` matches exactly one `option.id` (for `mcq`).
  2. All `options` have strictly unique rendered payloads (for NVR, compare canonical `ShapeState` JSON tuples, not raw SVG strings).
  3. `len(q.hints) >= 2` and `q.explanation` is non-empty.

### 6.2 Subject Generators to Implement

* **Maths (`generators/maths.py`):**
  1. `maths.times_tables_inverse` (answer-first exact division & multiplication)
  2. `maths.place_value_rounding` (nearest 10, 100, 1000)
  3. `maths.fractions_of_amounts` (answer-first clean integers)
  4. `maths.elapsed_time` (12-hour clock, 5–15 min steps at L1)
  5. `maths.perimeter_area` (rectangles with inline SVG labelled in `cm`)
  6. `maths.money_word_problems` (2-step UK `£`/`p` problems)
* **Verbal Reasoning (`generators/vr.py`):**
  1. `vr.letter_codes` (`+1/+2/-1` shifts; always include an `A B C ... Z` strip in `prompt`)
  2. `vr.number_sequences` (constant step, doubling, alternating `+a/+b`)
  3. `vr.hidden_words` (sampled from 40+ validated Year 4 sentences)
  4. `vr.compound_words` (pair one word from List 1 + List 2)
  5. `vr.odd_one_out` (4 words sharing a Year 4 category + 1 distractor)
* **Non-Verbal Reasoning (`generators/nvr/`):**
  * `ShapeState`: `kind` (`triangle | square | circle | arrow | pentagon | l_shape`), `rotation_deg` (`0 | 90 | 180 | 270`), `fill` (`empty | solid | striped | dotted`), `scale` (`0.7 | 1.0`), `count` (`1..4`), `flipped_x` (`bool`), `inner_dot` (`none | top_left | top_right | bottom_right | bottom_left`).
  * `svg_render.py`: Pure function `ShapeState -> SvgBlock` using unique `<pattern id="...">` prefixes per option ID so SVG defs never collide in the DOM.
  * Generators: `nvr.series_completion` (3 items + `?`), `nvr.matrix` (2×2 at L1–L2, 3×3 at L3), `nvr.odd_one_out`.
  * Rule budget: 1 changing attribute at L1, 2 at L2, up to 3 at L3.
* **English (`generators/english.py`):**
  * Procedural from `word_banks.yaml`: `english.synonyms_antonyms`, `english.homophones`, `english.apostrophes`, `english.word_classes`.
  * Curated from `passages.yaml`: `english.comprehension` (6–10 passages of 150–220 words, 4 tagged questions each).

---

## 7. Agentic Orchestration & `skills.md` Specification

### 7.1 `skills.md` Files (`backend/app/agents/`)

Create four concise Markdown files (`maths.skills.md`, `english.skills.md`, `vr.skills.md`, `nvr.skills.md`). Each must define:

1. **Persona:** Warm, patient UK Year 4 tutor; max 2–3 short sentences per turn.
2. **Hard Constraints:**
   * Maths/VR/NVR agents: *"NEVER invent questions in plain text. Always call a `generate_*` tool. Never reveal the answer on Hint 1 or Hint 2."*
   * English agent: May generate fresh Year 4 comprehension passages via structured JSON or call `generate_english_*` tools.
3. **Socratic Hint Ladder:**
   * Hint 1: Direct attention to the key feature.
   * Hint 2: Explain the underlying rule using `rule_summary`.
   * Hint 3: Walk through the first step together, using `distractor_tag` if the learner already submitted a wrong guess.

### 7.2 Side-Channel SSE Protocol (`POST /api/chat`)

Return `StreamingResponse(..., media_type="text/event-stream")` emitting:

* `event: question` → `data: <Question JSON without answer>`
* `event: tutor_token` → `data: {"delta": "..."}`
* `event: done` → `data: {}`

When a tool call executes:

1. Run deterministic generator & validator.
2. Cache `Question` server-side for grading.
3. Yield `event: question` immediately to the UI.
4. Return a compact JSON summary (`question_id`, `correct_option`, `rule_summary`, `distractors` map) as the `tool` message to the LLM.
5. Stream the LLM's brief coaching response as `event: tutor_token`.

---

## 8. API Specification

| Method & Path | Purpose |
| :--- | :--- |
| `GET /api/health` | Health check + DB connectivity. |
| `GET /api/skills` | List all 28 Year 4 skills with current `skill_mastery`. |
| `POST /api/sessions` | Create a session (`mode`, `subject_filter`, `target_count`). |
| `GET /api/sessions/{id}/next` | Adaptive 60/25/15 selector returns next verified `Question` (answer stripped) directly without LLM latency. |
| `POST /api/sessions/{id}/grade` | Deterministic grading: accepts `{question_id, response, hints_used, time_ms}`, saves `attempts` snapshot, updates `skill_mastery` (EMA + spaced repetition), returns `{is_correct, correct_answer, explanation, distractor_tag, updated_mastery}`. |
| `POST /api/chat` | SSE endpoint for Socratic hints, "explain my mistake", and agent-led English/tutoring turns. |
| `GET /api/parent/overview` | PIN-gated (`X-Parent-Pin` header): mastery heatmap, top 5 recurring `distractor_tag`s (14-day window), recent sessions. |
| `GET /api/parent/attempts/{id}` | PIN-gated: returns exact `question_snapshot_json` for visual mistake replay. |

---

## 9. Frontend UI/UX Specification

* **Tablet-First Design:** Minimum `48px` tap targets, generous padding, high-contrast SVG strokes (`#1e293b`), calm pastel-neutral palette.
* **Home (`/`):** Mode selector (**Learn**, **Practice**, **Sprint 5m**), Subject filter (**All**, **Maths**, **English**, **VR**, **NVR**), and a subtle lock icon for **Parent Dashboard**.
* **Practice Runner (`/practice`):**
  * **Main Stage (70% desktop / top on tablet):** Polymorphic `<BlockRenderer>` supporting `TextBlock`, `PassageBlock`, `SvgBlock`, and `MatrixBlock`, large A–D option cards, **"Need a hint?"** button, and instant deterministic grading feedback.
  * **Tutor Drawer (30% desktop / slide-over on tablet):** Quiet by default; auto-opens on wrong answers or when **"Need a hint?"** is tapped, streaming Socratic guidance from `/api/chat`.
  * **Session Summary:** Score, streak, skills practiced, and a **"Review Mistakes"** button.
* **Parent Dashboard (`/parent`):**
  * 4-digit PIN gate (configurable via `PARENT_PIN` env var, default `1234`).
  * Subject-grouped mastery bars + next review dates.
  * Plain-English recurring mistake list aggregated from `distractor_tag`.
  * Clickable attempt history rendering the exact saved `question_snapshot_json`.

---

## 10. Testing & Acceptance Criteria

The build is complete only when all of the following pass:

1. **Generator Property Tests (`pytest tests/test_generators.py`):** Every registered Maths, VR, NVR, and English generator runs across **200 random seeds × 3 difficulty levels** with zero `validate_question` errors, zero duplicate options, and 100% deterministic replay for identical seeds.
2. **SVG DOM Isolation:** NVR options rendered side-by-side in the browser display distinct `<pattern>` fills without ID collisions.
3. **Mastery & Spaced Repetition Tests (`pytest tests/test_mastery.py`):** Correct answers increase EMA and advance `next_review_at` (`1d -> 3d -> 7d -> 14d`); incorrect answers reset streak and schedule `1d` review.
4. **End-to-End Flow:** Starting a Practice session, answering questions (both right and wrong), triggering a streamed Socratic hint via `/api/chat`, and replaying a missed NVR SVG question in `/parent` all work without console or server errors.

---

## 11. Deployment & Environment

### `.env.example`

```env
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=your-key-here
LLM_MODEL=gpt-4o-mini
DATABASE_URL=sqlite:////data/brightspark.db
PARENT_PIN=1234
```

### Docker Compose

* Single service `brightspark` exposing port `8000`, mounting `./data:/data` for persistent SQLite storage.
* Include a lightweight `backup.sh` script using `sqlite3 /data/brightspark.db ".backup '/data/backups/brightspark_$(date +%F).db'"` for safe live WAL backups.