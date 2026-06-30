#!/usr/bin/env bash
set -euo pipefail

MAX_RETRIES="${DB_WAIT_RETRIES:-30}"
SLEEP_SECONDS="${DB_WAIT_INTERVAL:-2}"

echo "Waiting for database (max ${MAX_RETRIES} attempts)..."

for attempt in $(seq 1 "${MAX_RETRIES}"); do
  if python - <<'PY'
from app.db.database import engine
from sqlalchemy import text

with engine.connect() as connection:
    connection.execute(text("SELECT 1"))
print("Database is ready.")
PY
  then
    exit 0
  fi

  echo "Database not ready (attempt ${attempt}/${MAX_RETRIES}). Retrying in ${SLEEP_SECONDS}s..."
  sleep "${SLEEP_SECONDS}"
done

echo "Database did not become ready in time." >&2
exit 1
