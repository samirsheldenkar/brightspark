# BrightSpark 11+

Local-first UK 11+ exam preparation app (Python 3.12 + FastAPI + SQLite + React 19 + Tailwind CSS v4).

## Documentation

- **[Architectural & Technical Documentation](docs/architecture.md)** — system architecture, database schema & Alembic migrations, security/auth model, adaptive mastery engine, complete REST/SSE API reference, keyboard UX, and CI/CD pipeline.
- **[Year 4 Curriculum Alignment & Item-by-Item Question Guide](docs/curriculum-and-question-guide.md)** — detailed breakdown of all 32 Year 4 skills (12 Maths + MTC check, 8 English, 6 Verbal Reasoning, 6 Non-Verbal & Spatial Reasoning), Level 1–3 progression, 68 diagnostic misconception tags, and external DfE KS2, GL Assessment 11+, and ISEB Common Pre-Tests references.

## Local Development (Build from Source)

1. Copy `.env.example` to `.env` and set a private `PARENT_PIN` (at least 4 characters, not `1234`):
   ```bash
   cp .env.example .env
   ```
2. Build and start locally:
   ```bash
   docker compose up -d --build
   ```
   *(On macOS Colima VMs where loopback binds aren't forwarded to the host, add `BRIGHTSPARK_BIND_HOST=0.0.0.0` to `.env` and open `http://<colima-ip>:8000`.)*

## CI/CD (GitHub Actions + GHCR)

The workflow in [.github/workflows/ci-cd.yml](.github/workflows/ci-cd.yml) runs automatically on pull requests, pushes to `main`, and `v*.*.*` version tags:

1. **Test job:** builds the React/TypeScript frontend (`npm ci && npm run build`) and runs the full `pytest` suite (`uv run pytest -v`).
2. **Docker job:** builds the container image, runs an end-to-end startup & `/api/health` smoke test, and (on `main` pushes / version tags) publishes a multi-architecture (`linux/amd64`, `linux/arm64`) image to GitHub Container Registry:
   - `ghcr.io/samirsheldenkar/brightspark:latest` (on `main`)
   - `ghcr.io/samirsheldenkar/brightspark:sha-<commit>` (every published build)
   - `ghcr.io/samirsheldenkar/brightspark:<semver>` (on `vX.Y.Z` tags)

## Deploying on Another Server from GHCR

No source code or build tools are needed on the target server—just Docker and `docker-compose.prod.yml`.

1. On the server, create a directory with `docker-compose.prod.yml` and a `.env` file:
   ```env
   PARENT_PIN=your-private-pin
   # Optional for one family: separate sign-in password (if blank, the login page accepts PARENT_PIN).
   # Required (and different from PARENT_PIN) before inviting other families.
   APP_PASSWORD=your-learner-passcode
   # Required before creating family invite codes: the admin's sign-in email
   # ADMIN_EMAIL=you@example.com
   # Behind a reverse proxy: trust its X-Forwarded-For so sign-in lockouts are per user, not per proxy
   # TRUSTED_PROXIES=172.16.0.0/12
   # Optional: require a username alongside the password on the login page
   # APP_USERNAME=family
   # Optional: set to 0.0.0.0 to reach from other devices on your LAN (or leave 127.0.0.1 behind a reverse proxy)
   BRIGHTSPARK_BIND_HOST=0.0.0.0
   # Optional: add an OpenAI-compatible key for the AI Socratic tutor (leave blank for deterministic hints)
   LLM_BASE_URL=https://api.openai.com/v1
   LLM_API_KEY=
   LLM_MODEL=gpt-4o-mini
   ```
2. If the GHCR package is **private**, log in once on the server with a GitHub Personal Access Token (`read:packages` scope):
   ```bash
   echo "$GHCR_TOKEN" | docker login ghcr.io -u samirsheldenkar --password-stdin
   ```
   *(Alternatively, set the package visibility to **Public** under GitHub → Packages → `brightspark` → Package settings to pull without logging in.)*
3. Pull and start:
   ```bash
   docker compose -f docker-compose.prod.yml pull
   docker compose -f docker-compose.prod.yml up -d
   ```
4. To update to the latest build later:
   ```bash
   docker compose -f docker-compose.prod.yml pull && docker compose -f docker-compose.prod.yml up -d
   ```
