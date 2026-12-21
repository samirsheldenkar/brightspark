#!/usr/bin/env bash
set -euo pipefail

DB_PATH="${1:-/data/brightspark.db}"
BACKUP_DIR="${2:-/data/backups}"
KEEP="${BACKUP_KEEP:-14}"

if ! [[ "$KEEP" =~ ^[1-9][0-9]*$ ]]; then
  echo "BACKUP_KEEP must be a positive integer (got '$KEEP')" >&2
  exit 1
fi
if [ ! -f "$DB_PATH" ]; then
  echo "Database not found: $DB_PATH" >&2
  exit 1
fi

mkdir -p "$BACKUP_DIR"
STAMP="$(date +%F_%H%M%S)"
TARGET="${BACKUP_DIR}/brightspark_${STAMP}.db"

# sqlite3 dot-commands take single-quoted arguments; a quote inside the path is doubled.
ESCAPED_TARGET="${TARGET//\'/\'\'}"
sqlite3 "$DB_PATH" ".backup '${ESCAPED_TARGET}'"
echo "Backup saved to ${TARGET}"

# Keep only the newest $KEEP backups. Timestamped names sort oldest-first in glob order.
shopt -s nullglob
backups=("$BACKUP_DIR"/brightspark_*.db)
excess=$(( ${#backups[@]} - KEEP ))
for (( i = 0; i < excess; i++ )); do
  rm -f -- "${backups[i]}"
  echo "Removed old backup ${backups[i]}"
done
