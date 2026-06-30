# =============================================================================
# Stage 1 – Builder: install Python dependencies into a virtual environment
# =============================================================================
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --upgrade pip \
    && /opt/venv/bin/pip install -r requirements.txt

# =============================================================================
# Stage 2 – Runtime: minimal image with non-root user
# =============================================================================
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    APP_HOME=/app

WORKDIR ${APP_HOME}

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 1000 accounting \
    && useradd --uid 1000 --gid accounting --shell /bin/bash --create-home accounting

COPY --from=builder /opt/venv /opt/venv

# Runtime payload only — docs/, tests/, loadtests/, logs/ are excluded via .dockerignore
COPY --chown=accounting:accounting app ./app
COPY --chown=accounting:accounting migrations ./migrations
COPY --chown=accounting:accounting alembic.ini gunicorn_conf.py ./
COPY --chown=accounting:accounting scripts/entrypoint.sh scripts/wait-for-db.sh ./scripts/

RUN chmod +x scripts/entrypoint.sh scripts/wait-for-db.sh \
    && mkdir -p logs storage app/storage/attachments \
    && chown -R accounting:accounting logs storage app/storage

USER accounting

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health/ready || exit 1

ENTRYPOINT ["/app/scripts/entrypoint.sh"]
