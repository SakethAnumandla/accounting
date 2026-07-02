# Accounting Engine

Production-grade double-entry accounting REST API built with **FastAPI**, **SQLAlchemy 2**, **PostgreSQL**, and **Alembic**.

---

## Features

- Chart of accounts, journals, general ledger, financial statements
- Reports and exports (PDF, Excel, CSV)
- Audit logging and file attachments
- Docker deployment with health checks, migrations, and monitoring hooks

---

## Quick start (Docker)

```bash
cp .env.example .env
# Edit POSTGRES_PASSWORD and other settings

# Development
docker compose --profile dev up --build

# Production (nginx, redis, prometheus, grafana, backup)
docker compose --profile prod up --build -d
```

Startup: wait for DB → `alembic upgrade head` → Gunicorn (or Uvicorn when `RUN_MODE=development`).

---

## API

- Root: http://localhost:8000/
- Interactive docs: http://localhost:8000/docs
- Health: http://localhost:8000/health/ready

Business endpoints are served directly from the base URL (e.g. `http://localhost:8000`).

---

## Project structure

```
accounting-engine/
├── app/                 # Application code
├── migrations/          # Alembic revisions
├── scripts/             # entrypoint.sh, wait-for-db.sh, backup.sh
├── deploy/              # Nginx, Prometheus, Grafana (prod profile)
├── Dockerfile
├── docker-compose.yml
├── alembic.ini
├── gunicorn_conf.py
└── requirements.txt
```

---

## Configuration

Copy `.env.example` to `.env` and set at minimum:

| Variable | Description |
|----------|-------------|
| `POSTGRES_PASSWORD` | Database password |
| `DATABASE_URL` | Set automatically in Compose; override for external DB |
| `APP_ENV` | `development` or `production` |
| `RUN_MODE` | `development` (Uvicorn) or `production` (Gunicorn) |

Logs and uploads are written to `/app/logs` and `/app/storage` inside the container (Docker volumes in Compose).

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| DB connection refused | Use host `postgres` in Docker; `localhost` when running the app on the host |
| Migrations fail on startup | Ensure Postgres healthcheck passes; set `SKIP_DB_WAIT=true` only for debugging |
| Redis errors | Start the `redis` service (prod profile) or use `CACHE_BACKEND=memory` |
