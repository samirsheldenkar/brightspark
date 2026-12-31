# BrightSpark 11+ — Architectural & Technical Documentation

BrightSpark 11+ is a local-first, containerised UK Key Stage 2 (Year 4) and 11+ exam-preparation platform built with **FastAPI + SQLModel + SQLite WAL + Alembic** on the backend and **React 19 + TypeScript + Vite + Tailwind CSS v4** on the frontend.

The core engineering principle is **deterministic correctness first, AI tutoring second**: every question, diagram, answer key, and misconception tag is produced and verified by pure Python code (seeded RNG + curated YAML banks + programmatic SVG renderers), while an optional OpenAI-compatible LLM streams Socratic hints over Server-Sent Events (SSE) under strict server-side answer-leak controls.

---

## 1. High-Level System Architecture

```mermaid
flowchart LR
    subgraph Client["Browser SPA (React 19 + TypeScript + Tailwind v4)"]
        Login["/login (Passcode / User+Pass)"]
        Home["/ Home (Mode + Subject + MTC)"]
        Practice["/practice/:id (Runner + Keyboard + Tutor Drawer)"]
        Parent["/parent (PIN-Gated Dashboard + Replay)"]
    end

    subgraph App["Single Container (FastAPI + Uvicorn :8000)"]
        MW["Middleware Stack<br/>Security Headers + CSP → App Session Gate"]
        AuthAPI["/api/auth/*"]
        SessAPI["/api/sessions/*"]
        ChatAPI["/api/chat (SSE)"]
        ParentAPI["/api/parent/*"]
        HealthAPI["/api/health, /skills, /settings"]
        Static["Static SPA Assets (/assets + index.html fallback)"]

        Selector["Adaptive Selector<br/>(60/25/15 Buckets + Anti-Repeat)"]
        Generators["32 Deterministic Generators<br/>(Maths, English, VR, NVR/Spatial)"]
        Grading["Grading & Mastery Engine<br/>(EWMA α=0.25 + Spaced Rep)"]
        Tutor["Socratic Tutor Orchestrator<br/>(Deterministic Fallback + Optional LLM)"]
    end

    subgraph Storage["Local Persistence (/data)"]
        SQLite["SQLite (WAL Mode)<br/>10 SQLModel Tables + Alembic 0001–0005"]
        YAML["Curated YAML Banks<br/>(skills, distractors, English & VR)"]
    end

    LLM["Optional OpenAI-Compatible API"]

    Client -- "REST JSON + HttpOnly Cookie" --> MW
    Client -- "POST SSE Stream" --> MW
    MW --> AuthAPI & SessAPI & ChatAPI & ParentAPI & HealthAPI & Static
    SessAPI --> Selector --> Generators
    Generators --> YAML
    SessAPI --> Grading --> SQLite
    ChatAPI --> Tutor --> SQLite
    Tutor -. "Optional (if LLM_API_KEY set)" .-> LLM
    ParentAPI --> SQLite
```

### Technology Stack

| Layer | Technology | Key Details |
| :--- | :--- | :--- |
| **Backend Runtime** | Python 3.12, FastAPI, Uvicorn | Single async ASGI process serving both `/api/*` and built frontend SPA |
| **Data & Migrations** | SQLModel, SQLAlchemy 2.x, SQLite (WAL), Alembic | `journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=5000`; migrations run automatically on startup |
| **Validation & Serialization** | Pydantic v2, `orjson`, PyYAML | Polymorphic `ContentBlock` schema + strict SVG allow-list validator |
| **AI Tutor Integration** | `openai` AsyncOpenAI client (optional) | Works 100% offline with deterministic 3-step hint ladder if `LLM_API_KEY` is blank |
| **Frontend** | React 19, TypeScript, Vite 6, Tailwind CSS v4, React Router v7, Lucide Icons | Polymorphic block renderer, keyboard-first runner, SSE parser |
| **Packaging & CI/CD** | Multi-stage Dockerfile (`node:22-slim` → `python:3.12-slim`), GitHub Actions, GHCR | Multi-arch (`linux/amd64`, `linux/arm64`) published to `ghcr.io/samirsheldenkar/brightspark` |

---

## 2. Repository Layout

```text
brightspark/
├── .github/workflows/ci-cd.yml        # Automated tests, container smoke test, multi-arch GHCR publish
├── Dockerfile                         # Stage 1: Node frontend build; Stage 2: uv Python runtime
├── docker-compose.yml                 # Local build-from-source compose file
├── docker-compose.prod.yml            # Remote-server compose pulling prebuilt GHCR image
├── scripts/
│   ├── docker-entrypoint.sh           # Non-root privilege drop (app:app or bind-mount UID fallback)
│   └── backup.sh                      # Safe SQLite online `.backup` utility
├── docs/
│   ├── architecture.md                # This document
│   └── curriculum-and-question-guide.md # Item-by-item guide to all 32 skills & external references
├── backend/
│   ├── alembic/versions/              # 0001_initial → 0004_session_preset
│   ├── content/
│   │   ├── skills.yaml                # 32 Year 4 skill definitions
│   │   ├── distractors.yaml           # 68 diagnostic misconception tags & parent-friendly labels
│   │   ├── english/                   # word_banks.yaml, spelling_grammar.yaml, passages.yaml
│   │   └── vr/                        # word_puzzles.yaml, hidden_words.yaml
│   ├── app/
│   │   ├── main.py                    # App factory, lifespan migrations/seeding, middleware, SPA fallback
│   │   ├── config.py                  # Pydantic Settings + startup PIN/password validation
│   │   ├── security.py                # SlidingWindowLimiter, PinGuard, TokenStore, constant-time compare
│   │   ├── db/                        # database.py, models.py, seed.py
│   │   ├── schemas/                   # question.py (ContentBlock + SVG validator), api.py (DTOs)
│   │   ├── routers/                   # auth.py, health.py, sessions.py, chat.py, parent.py
│   │   ├── services/                  # selector.py, grading.py, mastery.py, reveal.py
│   │   ├── generators/                # base.py, maths.py, maths_y4b.py, english.py, vr.py, nvr/
│   │   └── agents/                    # orchestrator.py + {maths,english,vr,nvr}.skills.md personas
│   └── tests/                         # 142 pytest tests (API, security, generators, grading, SVG, Y4 fixes)
└── frontend/
    └── src/
        ├── App.tsx                    # Auth status gate & React Router routes
        ├── lib/                       # api.ts (fetch wrapper), sse.ts (POST SSE stream parser)
        ├── types/api.ts               # TypeScript contracts mirroring backend Pydantic DTOs
        ├── pages/                     # Login.tsx, Home.tsx, Practice.tsx, ParentDashboard.tsx
        └── components/                # QuestionStage, AnswerInput, TutorDrawer, blocks/*
```

---

## 3. Database Schema & Migrations

SQLite runs in **WAL mode** with foreign keys enforced. Schema changes are managed by Alembic (`backend/alembic/versions/`) and applied automatically in `lifespan()` on startup (including legacy database auto-stamping for pre-Alembic installs):

- `0001_initial.py` — Core 7 tables (`learner_settings`, `skills`, `sessions`, `pending_questions`, `attempts`, `skill_mastery`, `chat_messages`)
- `0002_hints_given.py` — Adds `pending_questions.hints_given` for server-enforced progressive hint unlocking
- `0003_session_skill_filter.py` — Adds `sessions.skill_filter` for single-skill sessions and MTC lock
- `0004_session_preset.py` — Adds `sessions.preset` (`"standard" | "mtc"`) for statutory 6-second MTC enforcement
- `0006_parent_token_binding.py` — Adds `user_sessions.app_session_hash` so each Parent Dashboard token is bound to the app session that unlocked it (signing out ends both); drops unbound legacy parent tokens
- `0005_multi_user_accounts.py` — Multi-family beta schema: creates `accounts`, `invites`, `learners`, and `user_sessions`; moves per-child preferences off singleton `learner_settings` onto `learners`; adds `learner_id` ownership to `sessions`, `attempts`, and composite PK `(learner_id, skill_id)` on `skill_mastery`, losslessly preserving existing single-user data under the bootstrap admin account & default learner.

### Entity-Relationship Overview

```mermaid
erDiagram
    LEARNER_SETTINGS {
        int id PK
        string active_year_band
        string exam_board_focus
        int difficulty_cap
        int daily_target
        datetime updated_at
    }
    SKILLS {
        string id PK
        string subject
        string category
        string title
        string year_band
        string exam_boards
        string generator_key
        string generator_params_json
        string interaction
        string rule_summary
    }
    SKILL_MASTERY {
        string skill_id PK,FK
        float mastery_score
        int streak
        int attempts_count
        datetime next_review_at
        datetime updated_at
    }
    SESSIONS {
        string id PK
        string mode
        string year_band
        string exam_board
        string subject_filter
        string skill_filter
        string preset
        int target_count
        int timer_seconds
        datetime started_at
        datetime ended_at
    }
    PENDING_QUESTIONS {
        string question_id PK
        string session_id FK
        string skill_id FK
        text question_json
        datetime created_at
        datetime graded_at
        int hints_given
    }
    ATTEMPTS {
        string id PK
        string session_id FK
        string question_id FK
        string skill_id FK
        int seed
        int difficulty
        string year_band
        text question_snapshot_json
        string learner_response
        bool is_correct
        bool is_retry
        string distractor_tag
        int hints_used
        int time_ms
        datetime created_at
    }
    CHAT_MESSAGES {
        string id PK
        string session_id FK
        string question_id
        string role
        text content
        datetime created_at
    }

    SKILLS ||--|| SKILL_MASTERY : tracks
    SESSIONS ||--o{ PENDING_QUESTIONS : serves
    SESSIONS ||--o{ ATTEMPTS : records
    SESSIONS ||--o{ CHAT_MESSAGES : logs
    SKILLS ||--o{ PENDING_QUESTIONS : instantiates
    SKILLS ||--o{ ATTEMPTS : measures
    PENDING_QUESTIONS ||--o{ ATTEMPTS : grades
```

### Key Integrity Mechanisms
- **Server-side answer store:** `pending_questions.question_json` stores the full `Question` (including `answer`, `accepted_answers`, and `distractor_tag`s) on the server. Client payloads are produced via `Question.sanitize_for_client()`, which strips all answers and distractor tags before transmission.
- **Atomic first-grade claiming:** `claim_first_grade()` executes an atomic `UPDATE pending_questions SET graded_at = :now WHERE question_id = :id AND graded_at IS NULL` and checks `rowcount == 1`. This prevents race-condition double-grading or duplicate mastery updates under concurrent requests.
- **Immutable attempt snapshots:** Every `attempts` row saves `question_snapshot_json`, enabling exact parent replay even if YAML banks or generators are later updated.
- **Re-serving unanswered questions:** `GET /api/sessions/{id}/next` checks if the latest `pending_questions` row has `graded_at IS NULL`; if so, it re-serves the same question along with `hints_given` and server-calculated `elapsed_ms` so page reloads cannot skip hard questions or reset an MTC item timer.

---

## 4. Polymorphic Question Schema & Generator Harness

All 32 generators conform to a single typed contract in `backend/app/schemas/question.py` and `backend/app/generators/base.py`:

### Content Blocks (`ContentBlock` union)
1. **`TextBlock`** (`type: "text"`) — Plain prompt text with lightweight `**highlight**` emphasis and special handling for the A–Z `Alphabet Reference Strip` (rendered in `TextBlockView.tsx` as a 26-column single-row tile grid on desktop/tablet and 13×2 on mobile, with every 5th anchor letter `E/5, J/10, O/15, T/20, Y/25` subtly highlighted).
2. **`PassageBlock`** (`type: "passage"`) — Title, numbered paragraphs/lines, and `highlight_lines` support for comprehension texts.
3. **`SvgBlock`** (`type: "svg"`) — Programmatically generated inline SVG (fraction walls, measuring jugs, polygons with tick/right-angle marks, angles, reflection grids, coordinate grids, bar charts, pictograms, tables, time graphs, NVR shapes, chiral spatial tiles).
4. **`MatrixBlock`** (`type: "matrix"`) — `rows × cols` grid of `TextBlock | SvgBlock | null` cells (`null` renders the dashed `?` slot for NVR series, 2×2 matrices, and `A → B :: C → ?` analogies).

### Generator Invariants (`validate_question`)
Every generated `Question` is validated before leaving the generator:
- **Local deterministic RNG:** Every generator receives `(difficulty, seed, params)` and instantiates `rng = random.Random(seed)` locally — never mutating global random state.
- **Option integrity:** MCQ items have 4–5 sequential options (`A..D` or `A..E`), exactly one matching `answer` with `distractor_tag=None`, and all other options carrying a tag registered in `backend/content/distractors.yaml`.
- **Strict uniqueness:** Text options are deduplicated case-insensitively (`build_text_mcq`) or preserved in fixed slot order (`build_fixed_mcq` for GL "Spot the Mistake" `A–D` + `E: No mistake` and coordinate point labels `P–T`). SVG options are deduplicated using symmetry-normalized `option_visual_keys` (accounting for rotational and reflectional symmetries of circles, squares, triangles, pentagons, arrows, and chiral L-shapes).
- **Curriculum Ceiling Rule:** Any item carrying `metadata.stretch_year` (e.g., `"Y5"`) is rejected by `validate_question` unless `difficulty == 3` and `stretch_year` is strictly above `year_band`.
- **SVG Safety Allow-List (`validate_svg_markup`):** Parses XML with `xml.etree.ElementTree`, rejects any non-`<svg>` root or non-allowlisted tags/attributes (blocking `<script>`, `<foreignObject>`, `on*` event handlers, `style`, `href`/`xlink:href`), and enforces via case-insensitive regex that every `url(...)` reference targets only a local `#` fragment (`#pat-...`).

---

## 5. Adaptive Selection, Mastery, Grading & Session Modes

### Adaptive Skill Selection (`backend/app/services/selector.py`)
For each question in a session (unless pinned via `skill_filter`), skills in the eligible cumulative year band (`Y4` → `{Y4}`, `Y5` → `{Y4, Y5}`, `Y6` → `{Y4, Y5, Y6}`) and subject filter are partitioned into three buckets sampled with **60% / 25% / 15%** weights (avoiding back-to-back repeats of the immediately preceding skill when multiple skills exist):

| Bucket | Weight | Qualification Criteria | Selection Rule |
| :--- | :---: | :--- | :--- |
| **Due / Weak** | 60% | `attempts_count > 0` and (`next_review_at <= now` or `mastery_score < 0.55`) | Random choice from the 3 weakest / most overdue skills |
| **Active / Unseen** | 25% | `attempts_count == 0` or `0.55 <= mastery_score < 0.80` | Weighted 2× toward current `year_band` when multi-band |
| **Retention / Stretch** | 15% | `mastery_score >= 0.80` | Uniform random |

**Difficulty Mapping:**
- `attempts_count == 0` or `mastery_score < 0.45` → **Level 1** (Foundation)
- `0.45 <= mastery_score <= 0.75` → **Level 2** (Secure Year 4)
- `mastery_score > 0.75` → **Level 3** (11+ Stretch)
- Clamped to `[1, LearnerSettings.difficulty_cap]`.

**Session-Wide Anti-Repeat:**
- English bank generators track used `metadata.item_key` (and comprehension tracks `passage_question_id` + keeps English-only sessions anchored to the same passage until exhausted).
- On top of bank exclusion, `sessions.py` computes a content-identity SHA-1 `question_fingerprint(q)` (prompt + sorted option payloads with pattern IDs normalized) and retries up to 25 fresh seeds so single-skill 30-question sessions repeat zero items across Maths, English, VR, NVR, and MTC.

### Mastery & Spaced Repetition (`backend/app/services/mastery.py`)
Updated **only on the first (primary) attempt** per question (`is_retry == False`) using an Exponential Moving Average (`α = 0.25`, starting at `0.30`):

$$\text{mastery}_{\text{new}} = \text{clamp}_{[0, 1]}\bigl(0.75 \cdot \text{mastery}_{\text{old}} + 0.25 \cdot \text{credit}\bigr)$$

| Outcome | Performance Credit | Streak Update | Next Review Interval |
| :--- | :---: | :--- | :--- |
| Correct, 0 hints | `1.00` | `streak += 1` | Streak 1 → 1d, 2 → 3d, 3 → 7d, 4+ → 14d |
| Correct, 1 hint | `0.75` | `streak += 1` | Same spaced-repetition ladder |
| Correct, 2+ hints | `0.50` | `max(1, streak)` (held) | 1 day |
| Incorrect | `0.00` | Reset to `0` | 1 day |

### Session Modes & Answer Reveal Policy (`backend/app/services/reveal.py`)

| Mode / Preset | Timer | Retries | Tutor / Hints | Answer Reveal Timing |
| :--- | :--- | :--- | :--- | :--- |
| **Learn** | Untimed | Up to **3 tries** per question; wrong MCQ options are immediately crossed out & disabled while remaining options stay clickable | Enabled (auto-opens on wrong try) | Revealed on correct answer or after 3rd wrong try |
| **Practice** | Untimed | Single try (`max_attempts = 1`) | Enabled | Immediate after grading |
| **Sprint** | 5m (Y4) / 10m (Y5/Y6) + 5s server grace | Single try | Disabled (`403` during active sprint) | Immediate after grading |
| **MTC Tables (`preset="mtc"`)** | **25 items × 6s/item** (+ 2s server network grace) with **3s pause** between items | Single try; blank or late → `mtc_time_out` | Disabled | Immediate during 3s pause |
| **Mock** *(Phase 2)* | Exam-calibrated | Single try | Disabled | Withheld until session end |

### Deterministic Grading (`backend/app/services/grading.py`)
- **MCQ:** Case-insensitive option ID match; wrong answers return the exact `Option.distractor_tag`.
- **Short text:** Normalized lowercase, collapsed whitespace, stripped trailing punctuation; matches `answer` or `accepted_answers`.
- **Numeric:** Parses exact `Decimal` (rejecting `NaN`/`Infinity`) and `Fraction` (`a/b`), handles UK money (`£` prefix or `150p` → `£1.50`), and strips standard unit suffixes (`minutes`/`mins`/`min`, `seconds`/`secs`/`sec`, `days`/`day`, `cm²`/`cm2`, `m²`/`m2`, `°c`, `km`, `cm`, `mm`, `kg`, `ml`, `m`, `g`, `l`, `%`, `°`). Tolerance is `< 1e-9`.

---

## 6. Security & Privacy Architecture

1. **Multi-Account Two-Layer Authentication & Tenant Isolation (`backend/app/deps.py`, `backend/app/security.py`):**
   - **Per-Family Accounts & Password Hashing:** Passwords and Parent PINs are stored as salted `scrypt` hashes (`hashlib.scrypt`, `n=16384, r=8, p=1`) in `accounts`. On startup, `seed_database()` bootstraps and keeps the owner's admin account synced with `.env` (`ADMIN_EMAIL` / `APP_USERNAME`, `APP_PASSWORD`, `PARENT_PIN`), while additional families register via admin-issued invite codes (`SPARK-XXXX-XXXX`, atomically claimed via `UPDATE invites ... WHERE uses_count < max_uses`).
   - **Persistent DB Sessions (`user_sessions`):** Both the `HttpOnly; SameSite=Lax` app cookie (`brightspark_session`, `Secure` over HTTPS, via `X-Forwarded-Proto` from a trusted proxy, or forced with `SESSION_COOKIE_SECURE`) and Parent Dashboard Bearer tokens are stored as SHA-256 hashes in `user_sessions` so logins survive restarts and can be revoked server-side. Each parent token records the hash of the app session that unlocked it (`app_session_hash`) and is rejected with any other cookie; signing out deletes both. App sessions also store `active_learner_id` for seamless sibling switching.
   - **Multi-Family Preconditions:** Invite codes can only be created (and registration only succeeds) once `ADMIN_EMAIL` is set and `APP_PASSWORD` is set and differs from `PARENT_PIN`. If invited families exist without that, the server refuses to start. The admin's password and PIN always come from `.env`; when `seed_database()` detects they changed it signs out the admin's existing sessions. Families change their own password and PIN in the Parent Dashboard (`/api/parent/account/password`, `/api/parent/account/pin`), which signs out their other sessions.
   - **Strict Ownership & Cross-Tenant Isolation:** Every protected route depends on `require_auth_context` or `require_parent_context` (which additionally asserts the Parent Bearer token belongs to the same `account_id` as the app session cookie). All learner, session, attempt, mastery, and chat queries filter by `account_id` / owned `learner_id`, returning `404` on cross-tenant IDs (IDOR prevention). Practice session and tutor endpoints additionally require the session to belong to the currently selected learner, so siblings cannot grade or end each other's sessions.
2. **Brute-Force & Rate Protection (`backend/app/security.py`):**
   - App sign-in uses `LoginThrottle`: 5 failures per email + client IP, 30 per client IP, and 50 per email across all IPs, each giving a 15-minute lockout (`429` + `Retry-After`). A successful sign-in only clears the email + IP counter. Parent PIN checks use a `PinGuard` keyed by account + client IP (5 failures).
   - The client IP comes from `X-Forwarded-For` only when the direct peer is listed in `TRUSTED_PROXIES`; otherwise the socket peer address is used.
   - Constant-time credential checks via `hmac.compare_digest`; sign-in with an unknown email still runs a scrypt check so response time does not reveal which emails have accounts.
   - Sliding-window rate limiter on `/api/chat` (default 20 requests/min/client).
3. **HTTP Security Headers (`main.py`):**
   - Applied outermost (including on `401` responses): `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, and strict `Content-Security-Policy` (`default-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'`).
4. **Socratic AI Tutor Guardrails (`backend/app/agents/orchestrator.py`):**
   - Server strips `correct_answer`, `explanation`, and `distractors` from the LLM context until `answer_revealed()` is true.
   - Progressive hint ladder enforced server-side via `pending_questions.hints_given` (asking for Hint 3 before Hint 1 only unlocks Hint 1).
   - `explain_mistake` returns `409` until a wrong attempt exists and the answer is revealed.
   - Tool calls (`generate_question`) push sanitized questions over the SSE `question` side-channel event and strip answers from the tool result sent back to the LLM.
   - If `LLM_API_KEY` is unset or the upstream model errors/truncates, the orchestrator seamlessly streams deterministic hints and explanations.

---

## 7. Complete API Reference

All `/api/*` endpoints require a valid `brightspark_session` cookie except `/api/health` and `/api/auth/*`.

### Authentication & Learner Profiles (`/api`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/auth/status` | Public | Returns `{authenticated, username_required, account, active_learner_id, learners}` |
| `POST` | `/api/auth/login` | Public | Validates credentials against `accounts` (`scrypt`); creates DB `user_sessions` row + `HttpOnly` cookie |
| `POST` | `/api/auth/register` | Public + Invite Code | Atomically claims invite code, creates isolated family `Account` + first `Learner` + 32 baseline mastery rows, and signs in |
| `POST` | `/api/auth/logout` | Public | Revokes DB session token and deletes session cookie |
| `GET` | `/api/learners` | App session | Lists all child profiles belonging to the signed-in family account |
| `POST` | `/api/learners/select` | App session | Switches `active_learner_id` on the current session (strictly owned by account) |

### Health & Curriculum (`/api`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Public | DB probe, `llm_configured`, `skills_count` (`32`) |
| `GET` | `/api/skills` | App session | Lists seeded skills + mastery (`?year_band=Y4&subject=maths`) |
| `GET` | `/api/settings` | App session | Current learner settings + `available_year_bands` |

### Practice Sessions (`/api/sessions`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/sessions` | App session | Create session (`mode`, `year_band`, `subject_filter`, optional `skill_filter`, `preset: "standard" \| "mtc"`, `target_count`, `exam_board`) |
| `GET` | `/api/sessions/{id}` | App session | Fetch session state, remaining timer, attempts (snapshots included once ended) |
| `GET` | `/api/sessions/{id}/next` | App session | Serve next sanitized question (or re-serve unanswered question with `hints_given` & `elapsed_ms`) |
| `POST` | `/api/sessions/{id}/grade` | App session | Grade response; returns `is_correct`, `attempt_number`, `max_attempts`, `eliminated_options`, `can_retry`, conditional `correct_answer`/`explanation`, `updated_mastery` |
| `POST` | `/api/sessions/{id}/end` | App session | Finalise session and return full summary with question snapshots |

### Socratic Tutor (`/api/chat`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/chat` | App session | Streams SSE events (`question`, `tutor_token`, `error`, `done`) for `hint`, `explain_mistake`, `freeform`, or `generate_english` |

### Parent Dashboard (`/api/parent`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/parent/verify` | App session + `X-Parent-Pin` | Verifies Parent PIN; issues opaque Bearer token |
| `POST` | `/api/parent/logout` | App session + Parent Bearer | Revokes parent token |
| `GET` | `/api/parent/overview` | App session + Parent Bearer | Account, learners, settings, 32-skill mastery heatmap, top 5 recurring mistakes (14d), per-subject pacing, last 10 sessions, last 25 primary attempts (`?learner_id=...`) |
| `GET` | `/api/parent/attempts/{id}` | App session + Parent Bearer | Full immutable question snapshot + learner response for replay dialog (account-scoped) |
| `PATCH` | `/api/parent/settings` | App session + Parent Bearer | Update `active_year_band`, `exam_board_focus`, `difficulty_cap`, `daily_target` (optional `learner_id`) |
| `POST` | `/api/parent/reset` | App session + Parent Bearer | Reset mastery for one `skill_id` (`scope: "skill"`) or all skills (`scope: "all"`) for a learner |
| `POST` | `/api/parent/learners` | App session + Parent Bearer | Create an additional child profile (up to 8 per family) with 32 baseline mastery rows |
| `PATCH` | `/api/parent/learners/{id}` | App session + Parent Bearer | Rename child, change avatar colour, or update per-child settings |
| `DELETE` | `/api/parent/learners/{id}` | App session + Parent Bearer | Cascade-delete a child profile and its data (blocks deleting the last remaining learner) |
| `GET` | `/api/parent/invites` | App session + Admin Parent Bearer | List invite codes generated by the admin account (`403` for non-admins) |
| `POST` | `/api/parent/invites` | App session + Admin Parent Bearer | Generate a new `SPARK-XXXX-XXXX` family invite code (`note`, `max_uses`, `expires_days`); `409` until `ADMIN_EMAIL` and a separate `APP_PASSWORD` are configured |
| `DELETE` | `/api/parent/invites/{code}` | App session + Admin Parent Bearer | Revoke an invite code |
| `POST` | `/api/parent/account/password` | App session + Parent Bearer | Change the family's sign-in password (`current_password`, `new_password`); signs out other sessions. `403` for the admin (set in `.env`) |
| `POST` | `/api/parent/account/pin` | App session + Parent Bearer | Change the family's Parent PIN (`current_pin`, `new_pin`); ends other parent sessions. `403` for the admin |

---

## 8. Frontend UX & Keyboard Navigation

- **Route Protection (`App.tsx`):** Checks `/api/auth/status` on boot without flashing content; redirects unauthenticated traffic to `/login` and automatically locks the UI if any request receives `401 Authentication required.`.
- **Keyboard-First Runner (`Practice.tsx`, `AnswerInput.tsx`, `QuestionStage.tsx`):**
  - Numeric/short-text inputs auto-focus on every new question and retry (critical for 6-second MTC pacing).
  - **MCQ:** Keys `A`–`E` pick & submit remaining (non-eliminated) options; `H` requests the next hint.
  - **After Grading:** `→` advances to Next Question / See Summary; `Enter` advances once retries are complete (safely disabled while typing in the Tutor chat box or on focused buttons).
  - **Mistake Review:** `←` / `→` navigates between missed questions; `Esc` returns to the Session Summary.
- **Stretch Badges:** Any Level 3 item carrying `metadata.stretch_year` (e.g. `Year 5 Stretch`) displays an indigo badge during practice and in the Parent Attempt Replay dialog.

---

## 9. Deployment, Operations & Verification

### Environment Variables
| Variable | Required | Default | Description |
| :--- | :---: | :--- | :--- |
| `PARENT_PIN` | **Yes** | *(none)* | Private 4+ char PIN for Parent Dashboard (refuses weak defaults) |
| `APP_PASSWORD` | For multi-family | Falls back to `PARENT_PIN` | Admin sign-in password (3+ chars). Must be set and differ from `PARENT_PIN` before inviting families |
| `APP_USERNAME` | No | `""` | If set, login page requires both email/username and password |
| `ADMIN_EMAIL` | For multi-family | `APP_USERNAME` or `admin@brightspark.local` | Admin sign-in email; required before creating invite codes |
| `TRUSTED_PROXIES` | Behind a proxy | `""` | Comma-separated proxy IPs/CIDRs whose `X-Forwarded-For`/`X-Forwarded-Proto` are trusted |
| `SESSION_COOKIE_SECURE` | No | auto | Force the session cookie's `Secure` flag (`true`/`false`) |
| `DATABASE_URL` | No | `sqlite:///./data/brightspark.db` | SQLite path (`/data/brightspark.db` in Docker) |
| `BRIGHTSPARK_BIND_HOST` | No | `127.0.0.1` | Host bind IP (`0.0.0.0` for Colima VM or LAN access) |
| `BRIGHTSPARK_PORT` | No | `8000` | Host port in `docker-compose.prod.yml` |
| `LLM_BASE_URL` | No | `https://api.openai.com/v1` | OpenAI-compatible chat completions base URL |
| `LLM_API_KEY` | No | `""` | Blank runs 100% deterministic offline mode |
| `LLM_MODEL` | No | `gpt-4o-mini` | Model ID for the Socratic tutor |

### Container Runtime & Backups
- `scripts/docker-entrypoint.sh` runs `chown -R app:app /data` and drops root via `setpriv --reuid=app --regid=app`. On bind-mount filesystems that forbid `chown` (such as macOS Colima `virtiofs`), it automatically falls back to dropping root to `/data`'s non-root owner UID/GID.
- `scripts/backup.sh` performs a safe online SQLite backup (`sqlite3 .backup`) into `/data/backups/` without corrupting WAL transactions.

### CI/CD & Test Suite
- **GitHub Actions (`.github/workflows/ci-cd.yml`):**
  1. `test` job: builds `frontend/` (`npm ci && npm run build`) and runs all **142 pytest tests** (`uv run pytest -v`), covering:
     - Property tests across all **32 skills × 200 seeds × 3 levels = 19,200 generated questions**
     - Single-skill 30-question zero-repeat session tests across English and Maths
     - Alembic migration & model-drift parity check (`alembic.command.check()`)
     - Auth gate, PIN lockout, rate limiting, answer-reveal policy, and SVG XSS rejection tests
  2. `docker` job: builds `linux/amd64`, starts a live container with a named volume, verifies `GET /api/health` and `GET /`, and (on `main` pushes / `v*.*.*` tags) publishes multi-arch (`linux/amd64,linux/arm64`) images to `ghcr.io/samirsheldenkar/brightspark`.
