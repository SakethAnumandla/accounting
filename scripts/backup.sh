#!/usr/bin/env bash
# Automated backup script for PostgreSQL and attachment storage.

set -euo pipefail

BACKUP_ROOT="${BACKUP_ROOT:-/backups}"
RETENTION_DAILY="${BACKUP_RETENTION_DAILY:-7}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
SCHEDULE="${1:-daily}"

PGHOST="${PGHOST:-postgres}"
PGUSER="${POSTGRES_USER:-postgres}"
PGDATABASE="${POSTGRES_DB:-accounting_engine}"

mkdir -p "${BACKUP_ROOT}/postgres" "${BACKUP_ROOT}/attachments" "${BACKUP_ROOT}/reports"

PG_DUMP_FILE="${BACKUP_ROOT}/postgres/${PGDATABASE}_${TIMESTAMP}.sql.gz"
pg_dump -h "${PGHOST}" -U "${PGUSER}" -d "${PGDATABASE}" | gzip > "${PG_DUMP_FILE}"
echo "PostgreSQL backup: ${PG_DUMP_FILE}"

STORAGE_DIR="${ATTACHMENTS_DIR:-/app/storage}"
if [[ -d "${STORAGE_DIR}" ]]; then
  ATTACHMENTS_ARCHIVE="${BACKUP_ROOT}/attachments/attachments_${TIMESTAMP}.tar.gz"
  tar -czf "${ATTACHMENTS_ARCHIVE}" -C "$(dirname "${STORAGE_DIR}")" "$(basename "${STORAGE_DIR}")"
  echo "Storage backup: ${ATTACHMENTS_ARCHIVE}"
fi

find "${BACKUP_ROOT}/postgres" -name "*.sql.gz" -mtime +"${RETENTION_DAILY}" -delete
find "${BACKUP_ROOT}/attachments" -name "*.tar.gz" -mtime +"${RETENTION_DAILY}" -delete
find "${BACKUP_ROOT}/reports" -name "*.tar.gz" -mtime +"${RETENTION_DAILY}" -delete 2>/dev/null || true

echo "Backup complete (${SCHEDULE})."
