#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${ROOT_DIR}"

echo "Starting Accounting Engine (APP_ENV=${APP_ENV:-development})..."

if [[ "${SKIP_DB_WAIT:-false}" != "true" ]]; then
  ./scripts/wait-for-db.sh
fi

if [[ "${SKIP_MIGRATIONS:-false}" != "true" ]]; then
  echo "Checking for legacy database schema..."
  LEGACY_OUTPUT=$(python -m app.db.legacy_migration)
  LEGACY_STATUS=$?
  if [[ "$LEGACY_STATUS" -ne 0 ]]; then
    echo "Legacy schema migration failed."
    exit "$LEGACY_STATUS"
  fi

  if echo "$LEGACY_OUTPUT" | grep -q "LEGACY_MIGRATED=1"; then
    echo "Legacy schema migrated; stamping Alembic head..."
    alembic stamp --purge head
  else
    echo "Running database migrations..."
    alembic upgrade head
  fi
fi

if [[ "${RUN_MODE:-production}" == "development" ]]; then
  echo "Starting Uvicorn (development mode)..."
  RELOAD_FLAG=""
  if [[ "${UVICORN_RELOAD:-false}" == "true" ]]; then
    RELOAD_FLAG="--reload"
  fi
  exec uvicorn app.main:app \
    --host "${HOST:-0.0.0.0}" \
    --port "${PORT:-8000}" \
    ${RELOAD_FLAG}
fi

echo "Starting Gunicorn with Uvicorn workers (production mode)..."
exec gunicorn app.main:app -c gunicorn_conf.py
