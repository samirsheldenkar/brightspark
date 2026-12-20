# Stage 1: Build React 19 + Vite + Tailwind CSS v4 frontend
FROM node:22-slim AS frontend-builder
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci || npm install
COPY frontend/ ./
RUN npm run build

# Stage 2: Python 3.12 runtime serving FastAPI + compiled static frontend
FROM python:3.12-slim AS runtime
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends sqlite3 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

ENV UV_LINK_MODE=copy
COPY backend/pyproject.toml backend/uv.lock* ./backend/
RUN cd backend && uv sync --no-dev

COPY backend/alembic.ini ./backend/alembic.ini
COPY backend/alembic ./backend/alembic
COPY backend/app ./backend/app
COPY backend/content ./backend/content
COPY scripts/backup.sh ./scripts/backup.sh
RUN chmod +x ./scripts/backup.sh
COPY --from=frontend-builder /build/frontend/dist ./frontend/dist

ENV PATH="/app/backend/.venv/bin:${PATH}"
ENV DATABASE_URL=sqlite:////data/brightspark.db
ENV FRONTEND_DIST_DIR=/app/frontend/dist
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["sh", "-c", "cd /app/backend && alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
