#!/usr/bin/env bash
set -euo pipefail

DB_PATH="${1:-/data/brightspark.db}"
BACKUP_DIR="${2:-/data/backups}"

mkdir -p "$BACKUP_DIR"
STAMP="$(date +%F_%H%M%S)"
TARGET="${BACKUP_DIR}/brightspark_${STAMP}.db"

sqlite3 "$DB_PATH" ".backup '${TARGET}'"
echo "Backup saved to ${TARGET}"

