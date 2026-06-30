#!/usr/bin/env bash
set -euo pipefail

cd /app

echo "Starting Accounting Engine (APP_ENV=${APP_ENV:-development})..."

if [[ "${SKIP_DB_WAIT:-false}" != "true" ]]; then
  ./scripts/wait-for-db.sh
fi

if [[ "${SKIP_MIGRATIONS:-false}" != "true" ]]; then
  echo "Running database migrations..."
  alembic upgrade head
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
