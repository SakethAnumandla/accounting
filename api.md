# Accounting Engine API Reference

Base URL (local development):

```bash
export BASE_URL="http://localhost:8000"
```

All JSON endpoints return a standardized envelope:

```json
{
  "success": true,
  "message": "Request completed successfully.",
  "data": {},
  "meta": {},
  "errors": []
}
```

Paginated list endpoints include pagination metadata in `meta`:

```json
{
  "meta": {
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total_records": 100,
      "total_pages": 5
    }
  }
}
```

---

## Root & Metrics

### `GET /` — API root

```bash
curl -s "${BASE_URL}/"
```

### `GET /metrics` — Prometheus metrics

Available when `METRICS_ENABLED=true`.

```bash
curl -s "${BASE_URL}/metrics"
```

---

## Health

### `GET /health/` — Health check

Returns service status, version, environment, and database connectivity.

```bash
curl -s "${BASE_URL}/health/"
```

### `GET /health/live` — Liveness probe

```bash
curl -s "${BASE_URL}/health/live"
```

### `GET /health/ready` — Readiness probe

Returns `503` when the database is unavailable.

```bash
curl -s "${BASE_URL}/health/ready"
```

---

## Chart of Accounts

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/chart-of-accounts/` | Create account |
| `GET` | `/chart-of-accounts/` | List accounts (paginated) |
| `GET` | `/chart-of-accounts/{account_id}` | Get account by ID |
| `PUT` | `/chart-of-accounts/{account_id}` | Update account |
| `DELETE` | `/chart-of-accounts/{account_id}` | Delete account |

### Create account — `POST`

**Body fields:** `account_code`, `account_name`, `account_type`, `normal_balance` (required); `description`, `parent_account_id`, `level`, `allow_posting`, `is_active`, `is_system`, `status`, `cash_flow_category` (optional).

**Enums:**
- `account_type`: `ASSET`, `LIABILITY`, `EQUITY`, `REVENUE`, `EXPENSE`
- `normal_balance`: `DEBIT`, `CREDIT`
- `status`: `ACTIVE`, `INACTIVE`, `LOCKED`
- `cash_flow_category`: `OPERATING`, `INVESTING`, `FINANCING`

```bash
curl -s -X POST "${BASE_URL}/chart-of-accounts/" \
  -H "Content-Type: application/json" \
  -d '{
    "account_code": "1000",
    "account_name": "Cash",
    "account_type": "ASSET",
    "normal_balance": "DEBIT",
    "description": "Main cash account",
    "allow_posting": true,
    "is_active": true,
    "status": "ACTIVE",
    "cash_flow_category": "OPERATING"
  }'
```

### List accounts — `GET`

**Query params:** `page`, `page_size`, `sort`, `order` (`asc`|`desc`), `search`, `account_type`, `status`, `is_active`

```bash
curl -s "${BASE_URL}/chart-of-accounts/?page=1&page_size=20&account_type=ASSET&status=ACTIVE&search=cash"
```

### Get account — `GET`

```bash
curl -s "${BASE_URL}/chart-of-accounts/1"
```

### Update account — `PUT`

```bash
curl -s -X PUT "${BASE_URL}/chart-of-accounts/1" \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "Cash on Hand",
    "description": "Updated description"
  }'
```

### Delete account — `DELETE`

```bash
curl -s -X DELETE "${BASE_URL}/chart-of-accounts/1"
```

---

## Journals

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/journals/` | Create draft journal |
| `GET` | `/journals/` | List journals (paginated) |
| `GET` | `/journals/{journal_id}` | Get journal by ID |
| `PUT` | `/journals/{journal_id}` | Update draft journal |
| `DELETE` | `/journals/{journal_id}` | Delete draft journal |
| `POST` | `/journals/{journal_id}/post` | Post journal to ledger |
| `POST` | `/journals/{journal_id}/reverse` | Reverse posted journal |

### Create journal — `POST`

Supports the `Idempotency-Key` header for safe retries.

**Body fields:** `journal_date`, `narration`, `journal_lines` (required); `reference_number`, `entry_type` (optional, default `MANUAL`).

Each line: `account_id`, `line_number`, `debit`, `credit`; optional `description`.

```bash
curl -s -X POST "${BASE_URL}/journals/" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: journal-create-$(uuidgen)" \
  -d '{
    "journal_date": "2026-06-30",
    "reference_number": "INV-001",
    "narration": "Office supplies purchase",
    "entry_type": "MANUAL",
    "journal_lines": [
      {
        "account_id": 5,
        "line_number": 1,
        "description": "Expense",
        "debit": "150.00",
        "credit": "0.00"
      },
      {
        "account_id": 1,
        "line_number": 2,
        "description": "Cash payment",
        "debit": "0.00",
        "credit": "150.00"
      }
    ]
  }'
```

### List journals — `GET`

**Query params:** `page`, `page_size`, `sort`, `order`, `search`, `status` (`DRAFT`|`POSTED`|`REVERSED`), `entry_type` (`MANUAL`|`SYSTEM`), `start_date`, `end_date`, `journal_date`, `reference_number`, `journal_number`

```bash
curl -s "${BASE_URL}/journals/?status=DRAFT&start_date=2026-01-01&end_date=2026-06-30&page=1"
```

### Get journal — `GET`

```bash
curl -s "${BASE_URL}/journals/1"
```

### Update journal — `PUT`

Only draft journals can be updated.

```bash
curl -s -X PUT "${BASE_URL}/journals/1" \
  -H "Content-Type: application/json" \
  -d '{
    "narration": "Updated narration",
    "journal_lines": [
      {
        "account_id": 5,
        "line_number": 1,
        "debit": "200.00",
        "credit": "0.00"
      },
      {
        "account_id": 1,
        "line_number": 2,
        "debit": "0.00",
        "credit": "200.00"
      }
    ]
  }'
```

### Delete journal — `DELETE`

```bash
curl -s -X DELETE "${BASE_URL}/journals/1"
```

### Post journal — `POST`

Posts a balanced draft journal to the general ledger.

```bash
curl -s -X POST "${BASE_URL}/journals/1/post"
```

### Reverse journal — `POST`

Creates a reversal entry for a posted journal.

```bash
curl -s -X POST "${BASE_URL}/journals/1/reverse"
```

---

## Ledger

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/ledger/general` | General ledger |
| `GET` | `/ledger/account/{account_id}` | Account ledger |
| `GET` | `/ledger/cash` | Cash ledger |
| `GET` | `/ledger/bank` | Bank ledger |
| `GET` | `/ledger/gst` | GST ledger |

**Common query params:** `page`, `page_size`, `sort`, `order`, `search`, `start_date`, `end_date`

### General ledger — `GET`

```bash
curl -s "${BASE_URL}/ledger/general?start_date=2026-01-01&end_date=2026-06-30&page=1&page_size=50"
```

### Account ledger — `GET`

```bash
curl -s "${BASE_URL}/ledger/account/1?start_date=2026-01-01&end_date=2026-06-30"
```

### Cash ledger — `GET`

```bash
curl -s "${BASE_URL}/ledger/cash?start_date=2026-01-01&end_date=2026-06-30"
```

### Bank ledger — `GET`

```bash
curl -s "${BASE_URL}/ledger/bank?start_date=2026-01-01&end_date=2026-06-30"
```

### GST ledger — `GET`

```bash
curl -s "${BASE_URL}/ledger/gst?start_date=2026-01-01&end_date=2026-06-30"
```

---

## Financial Statements

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/trial-balance/` | Trial balance |
| `GET` | `/profit-and-loss/` | Profit & loss statement |
| `GET` | `/balance-sheet/` | Balance sheet |
| `GET` | `/cash-flow/` | Cash flow statement |

**Query params:** `start_date`, `end_date` (ISO date format, e.g. `2026-06-30`)

### Trial balance — `GET`

```bash
curl -s "${BASE_URL}/trial-balance/?start_date=2026-01-01&end_date=2026-06-30"
```

### Profit and loss — `GET`

```bash
curl -s "${BASE_URL}/profit-and-loss/?start_date=2026-01-01&end_date=2026-06-30"
```

### Balance sheet — `GET`

```bash
curl -s "${BASE_URL}/balance-sheet/?start_date=2026-01-01&end_date=2026-06-30"
```

### Cash flow — `GET`

```bash
curl -s "${BASE_URL}/cash-flow/?start_date=2026-01-01&end_date=2026-06-30"
```

---

## Dashboard

### `GET /dashboard/` — Dashboard overview

```bash
curl -s "${BASE_URL}/dashboard/"
```

---

## Reports

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/reports/journal` | Journal report |
| `GET` | `/reports/ledger` | Ledger report |
| `GET` | `/reports/trial-balance` | Trial balance report |
| `GET` | `/reports/profit-loss` | Profit & loss report |
| `GET` | `/reports/balance-sheet` | Balance sheet report |
| `GET` | `/reports/cash-flow` | Cash flow report |

**Common query params:** `start_date`, `end_date`, `as_of_date`, `fiscal_year_id`, `accounting_period_id`, `account_id`, `account_ids` (comma-separated), `journal_status`, `account_type`, `entry_type`, `journal_number`, `reference_number`, `narration`, `search`, `period_preset` (`current_month`|`previous_month`|`current_year`|`custom`), `page`, `page_size`, `sort`, `order`, `stream`

### Journal report — `GET`

```bash
curl -s "${BASE_URL}/reports/journal?start_date=2026-01-01&end_date=2026-06-30&journal_status=POSTED"
```

### Ledger report — `GET`

```bash
curl -s "${BASE_URL}/reports/ledger?account_ids=1,2,3&start_date=2026-01-01&end_date=2026-06-30"
```

### Trial balance report — `GET`

```bash
curl -s "${BASE_URL}/reports/trial-balance?period_preset=current_month"
```

### Profit and loss report — `GET`

```bash
curl -s "${BASE_URL}/reports/profit-loss?start_date=2026-01-01&end_date=2026-06-30"
```

### Balance sheet report — `GET`

```bash
curl -s "${BASE_URL}/reports/balance-sheet?as_of_date=2026-06-30"
```

### Cash flow report — `GET`

```bash
curl -s "${BASE_URL}/reports/cash-flow?start_date=2026-01-01&end_date=2026-06-30"
```

---

## Report Exports

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/reports/export/pdf/{report_name}` | Export as PDF |
| `GET` | `/reports/export/excel/{report_name}` | Export as Excel |
| `GET` | `/reports/export/csv/{report_name}` | Export as CSV |

**Valid `report_name` values:** `journal`, `ledger`, `trial-balance`, `profit-loss`, `balance-sheet`, `cash-flow`

Accepts the same filter query params as the report endpoints above. Set `stream=true` on CSV exports for streaming download.

### Export PDF — `GET`

```bash
curl -s -o trial-balance.pdf \
  "${BASE_URL}/reports/export/pdf/trial-balance?start_date=2026-01-01&end_date=2026-06-30"
```

### Export Excel — `GET`

```bash
curl -s -o journal-report.xlsx \
  "${BASE_URL}/reports/export/excel/journal?start_date=2026-01-01&end_date=2026-06-30"
```

### Export CSV — `GET`

```bash
curl -s -o ledger-report.csv \
  "${BASE_URL}/reports/export/csv/ledger?start_date=2026-01-01&end_date=2026-06-30"
```

### Export CSV (streaming) — `GET`

```bash
curl -s -o ledger-report.csv \
  "${BASE_URL}/reports/export/csv/ledger?start_date=2026-01-01&end_date=2026-06-30&stream=true"
```

---

## Audit Logs

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/audit-logs/` | List audit logs (paginated) |
| `GET` | `/audit-logs/export/pdf` | Export audit logs as PDF |
| `GET` | `/audit-logs/export/excel` | Export audit logs as Excel |
| `GET` | `/audit-logs/export/csv` | Export audit logs as CSV |
| `GET` | `/audit-logs/module/{module}` | Audit logs by module |
| `GET` | `/audit-logs/entity/{entity}` | Audit logs by entity |
| `GET` | `/audit-logs/action/{action}` | Audit logs by action |
| `GET` | `/audit-logs/{audit_id}` | Get audit log by ID |

**Query params (list/export):** `start_date`, `end_date`, `module`, `entity`, `record_id`, `action`, `request_id`, `user_id`, `search`, `sort`, `order`, `page`, `page_size`

### List audit logs — `GET`

```bash
curl -s "${BASE_URL}/audit-logs/?start_date=2026-01-01&end_date=2026-06-30&page=1"
```

### Export audit logs — `GET`

```bash
curl -s -o audit-logs.pdf \
  "${BASE_URL}/audit-logs/export/pdf?start_date=2026-01-01&end_date=2026-06-30"

curl -s -o audit-logs.xlsx \
  "${BASE_URL}/audit-logs/export/excel?start_date=2026-01-01&end_date=2026-06-30"

curl -s -o audit-logs.csv \
  "${BASE_URL}/audit-logs/export/csv?start_date=2026-01-01&end_date=2026-06-30"
```

### Audit logs by module — `GET`

```bash
curl -s "${BASE_URL}/audit-logs/module/journal?page=1&page_size=20"
```

### Audit logs by entity — `GET`

```bash
curl -s "${BASE_URL}/audit-logs/entity/ChartOfAccount?page=1"
```

### Audit logs by action — `GET`

```bash
curl -s "${BASE_URL}/audit-logs/action/CREATE?page=1"
```

### Get audit log — `GET`

```bash
curl -s "${BASE_URL}/audit-logs/1"
```

---

## File Attachments

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/attachments/{journal_id}` | Upload attachment |
| `GET` | `/attachments/` | List attachments (paginated) |
| `GET` | `/attachments/{attachment_id}/download` | Download attachment |
| `DELETE` | `/attachments/{attachment_id}` | Delete attachment |

### Upload attachment — `POST`

Multipart form upload. Field name: `file`.

```bash
curl -s -X POST "${BASE_URL}/attachments/1" \
  -F "file=@/path/to/receipt.pdf"
```

### List attachments — `GET`

**Query params:** `page`, `page_size`, `sort`, `order`, `search`, `journal_id`, `mime_type`, `extension`, `start_date`, `end_date`, `min_size`, `max_size`, `filename`

```bash
curl -s "${BASE_URL}/attachments/?journal_id=1&page=1"
```

### Download attachment — `GET`

```bash
curl -s -o receipt.pdf "${BASE_URL}/attachments/1/download"
```

### Delete attachment — `DELETE`

```bash
curl -s -X DELETE "${BASE_URL}/attachments/1"
```

---

## Interactive API Docs

When the server is running, OpenAPI documentation is available at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`
