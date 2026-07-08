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

---

## Deploy on Render

1. Push this repo to GitHub and connect it in [Render](https://render.com).
2. Create a **Web Service** (or apply `render.yaml` as a Blueprint).
3. Set these environment variables in the Render dashboard:

| Variable | Value |
|----------|-------|
| `DATABASE_URL` | Your Aiven/Postgres URL (`postgres://` or `postgresql+psycopg://`) |
| `BIZWY_API_BASE_URL` | Bizwy API base URL |
| `BIZWY_USER_ID` | Bizwy user ID |
| `BIZWY_COMPANY_ID` | Bizwy company ID |

4. Render sets `PORT` automatically; Gunicorn binds to it on startup.
5. Migrations run automatically via `scripts/entrypoint.sh` before the server starts.

**Health check:** `/health/ready`

**Note:** File attachments are stored on the container filesystem and do not persist across redeploys. Use external object storage for production file retention.
