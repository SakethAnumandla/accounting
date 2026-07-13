# Accounting Engine — Complete API & Postman Testing Guide

**Version:** 1.0.0  
**Base URL (local):** `http://localhost:8000`  
**Interactive docs:** `http://localhost:8000/docs`  
**OpenAPI JSON:** `http://localhost:8000/openapi.json`

---

## 1. Postman setup

| Setting | Value |
|--------|--------|
| Environment variable `BASE_URL` | `http://localhost:8000` |
| Header `Content-Type` | `application/json` (except multipart / form) |
| Header `X-API-Key` | Required only when `API_KEY` is set in `.env` |
| Optional header `X-Company-Id` | Required only when `COMPANY_ID` is set |
| Optional header `Idempotency-Key` | Recommended for `POST /journals/` retries |

**Auth (when enabled):**

```http
X-API-Key: your-api-key
```

or

```http
Authorization: Bearer your-api-key
```

**Public paths (no API key):** `/`, `/health/*`, `/docs`, `/redoc`, `/openapi.json`, `/metrics`

---

## 2. Standard response envelope

All JSON APIs return:

```json
{
  "success": true,
  "message": "Human-readable message",
  "data": {},
  "meta": {},
  "errors": []
}
```

**Paginated list `meta`:**

```json
{
  "page": 1,
  "page_size": 20,
  "total_records": 100,
  "total_pages": 5
}
```

**Error example:**

```json
{
  "success": false,
  "message": "Validation failed.",
  "data": null,
  "meta": {},
  "errors": [
    { "field": "account_code", "message": "Field required" }
  ]
}
```

---

## 3. Common query parameters

| Param | Used by | Description |
|-------|---------|-------------|
| `page` | Lists | Page number (default `1`) |
| `page_size` | Lists | Page size (default `20`, max `100`; reports max `1000`) |
| `sort` | Lists | Sort field |
| `order` | Lists | `asc` or `desc` (default `desc`) |
| `search` | Lists | Free-text search |
| `start_date` | Reports / filters | `YYYY-MM-DD` |
| `end_date` | Reports / filters | `YYYY-MM-DD` |

---

## 4. Enums reference

| Enum | Values |
|------|--------|
| `account_type` | `ASSET`, `LIABILITY`, `EQUITY`, `REVENUE`, `EXPENSE` |
| `normal_balance` | `DEBIT`, `CREDIT` |
| `status` (account) | `ACTIVE`, `INACTIVE`, `LOCKED` |
| `cash_flow_category` | `OPERATING`, `INVESTING`, `FINANCING` |
| `journal status` | `DRAFT`, `POSTED`, `REVERSED` |
| `entry_type` | `MANUAL`, `SYSTEM` |
| Export `report_name` | `journal`, `ledger`, `trial-balance`, `profit-loss`, `balance-sheet`, `cash-flow` |

---

# API Reference

Replace `{{BASE_URL}}` with `http://localhost:8000` in Postman or curl.

---

## A. Health

### A1. Root

- **Method / URL:** `GET /`
- **Auth:** Public

**cURL**

```bash
curl -s "{{BASE_URL}}/"
```

**Input:** none

**Output**

```json
{
  "success": true,
  "message": "Accounting Engine API is running.",
  "data": { "version": "1.0.0" },
  "meta": {},
  "errors": []
}
```

---

### A2. Health check

- **Method / URL:** `GET /health/`
- **Auth:** Public

**cURL**

```bash
curl -s "{{BASE_URL}}/health/"
```

**Input:** none

**Output**

```json
{
  "success": true,
  "message": "Service is healthy.",
  "data": {
    "status": "healthy",
    "service": "Accounting Engine",
    "version": "1.0.0",
    "environment": "development",
    "database": "ok"
  },
  "meta": {},
  "errors": []
}
```

---

### A3. Liveness

- **Method / URL:** `GET /health/live`

**cURL**

```bash
curl -s "{{BASE_URL}}/health/live"
```

**Output**

```json
{
  "success": true,
  "message": "Application is live.",
  "data": { "status": "alive" },
  "meta": {},
  "errors": []
}
```

---

### A4. Readiness

- **Method / URL:** `GET /health/ready`  
- **Status:** `200` ready, `503` if DB down

**cURL**

```bash
curl -s "{{BASE_URL}}/health/ready"
```

**Output (ready)**

```json
{
  "success": true,
  "message": "Service is ready.",
  "data": {
    "status": "ready",
    "database": "ok",
    "environment": "development"
  },
  "meta": {},
  "errors": []
}
```

---

## B. Chart of Accounts

### B1. Create account

- **Method / URL:** `POST /chart-of-accounts/`
- **Status:** `201`

**cURL**

```bash
curl -s -X POST "{{BASE_URL}}/chart-of-accounts/" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: {{API_KEY}}" \
  -d '{
    "account_code": "1000",
    "account_name": "Cash",
    "description": "Petty cash and on-hand cash",
    "account_type": "ASSET",
    "normal_balance": "DEBIT",
    "parent_account_id": null,
    "level": 1,
    "allow_posting": true,
    "is_active": true,
    "is_system": false,
    "status": "ACTIVE",
    "cash_flow_category": "OPERATING"
  }'
```

**Input (body)**

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `account_code` | string | Yes | Unique code |
| `account_name` | string | Yes | |
| `description` | string | No | |
| `account_type` | enum | Yes | See enums |
| `normal_balance` | enum | Yes | `DEBIT` / `CREDIT` |
| `parent_account_id` | int | No | |
| `level` | int | No | Default `1` |
| `allow_posting` | bool | No | Default `true` |
| `is_active` | bool | No | Default `true` |
| `is_system` | bool | No | Default `false` |
| `status` | enum | No | Default `ACTIVE` |
| `cash_flow_category` | enum | No | Default `OPERATING` |

**Output**

```json
{
  "success": true,
  "message": "Account created successfully.",
  "data": {
    "id": 1,
    "account_code": "1000",
    "account_name": "Cash",
    "description": "Petty cash and on-hand cash",
    "account_type": "ASSET",
    "normal_balance": "DEBIT",
    "parent_account_id": null,
    "level": 1,
    "allow_posting": true,
    "is_active": true,
    "is_system": false,
    "status": "ACTIVE",
    "cash_flow_category": "OPERATING"
  },
  "meta": {},
  "errors": []
}
```

---

### B2. List accounts

- **Method / URL:** `GET /chart-of-accounts/`

**Query params:** `page`, `page_size`, `sort`, `order`, `search`, `account_type`, `status`, `is_active`

**cURL**

```bash
curl -s "{{BASE_URL}}/chart-of-accounts/?page=1&page_size=20&account_type=ASSET&is_active=true" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output**

```json
{
  "success": true,
  "message": "Accounts retrieved successfully.",
  "data": [
    {
      "id": 1,
      "account_code": "1000",
      "account_name": "Cash",
      "description": null,
      "account_type": "ASSET",
      "normal_balance": "DEBIT",
      "parent_account_id": null,
      "level": 1,
      "allow_posting": true,
      "is_active": true,
      "is_system": false,
      "status": "ACTIVE",
      "cash_flow_category": "OPERATING"
    }
  ],
  "meta": {
    "page": 1,
    "page_size": 20,
    "total_records": 1,
    "total_pages": 1
  },
  "errors": []
}
```

---

### B3. Get account by ID

- **Method / URL:** `GET /chart-of-accounts/{account_id}`

**cURL**

```bash
curl -s "{{BASE_URL}}/chart-of-accounts/1" \
  -H "X-API-Key: {{API_KEY}}"
```

**Input:** path `account_id` (int)

**Output:** same shape as create `data` object.

---

### B4. Update account

- **Method / URL:** `PUT /chart-of-accounts/{account_id}`

**cURL**

```bash
curl -s -X PUT "{{BASE_URL}}/chart-of-accounts/1" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: {{API_KEY}}" \
  -d '{
    "account_name": "Cash on Hand",
    "description": "Updated description",
    "is_active": true
  }'
```

**Input:** all fields optional (`account_name`, `description`, `account_type`, `normal_balance`, `parent_account_id`, `level`, `allow_posting`, `is_active`, `is_system`, `status`, `cash_flow_category`)

**Output:** updated account in `data`.

---

### B5. Delete account

- **Method / URL:** `DELETE /chart-of-accounts/{account_id}`

**cURL**

```bash
curl -s -X DELETE "{{BASE_URL}}/chart-of-accounts/1" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output**

```json
{
  "success": true,
  "message": "Account deleted successfully.",
  "data": null,
  "meta": {},
  "errors": []
}
```

> Fails if account has journal/ledger references.

---

## C. Journals

### C1. Create journal (draft)

- **Method / URL:** `POST /journals/`
- **Status:** `201`
- **Header:** optional `Idempotency-Key`

**cURL**

```bash
curl -s -X POST "{{BASE_URL}}/journals/" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: {{API_KEY}}" \
  -H "Idempotency-Key: journal-create-001" \
  -d '{
    "journal_date": "2026-07-13",
    "reference_number": "INV-1001",
    "source_type": "MANUAL",
    "source_id": null,
    "narration": "Cash sale",
    "entry_type": "MANUAL",
    "journal_lines": [
      {
        "account_id": 1,
        "line_number": 1,
        "description": "Cash received",
        "debit": "1000.00",
        "credit": "0.00"
      },
      {
        "account_id": 2,
        "line_number": 2,
        "description": "Sales revenue",
        "debit": "0.00",
        "credit": "1000.00"
      }
    ]
  }'
```

**Input (body)**

| Field | Type | Required |
|-------|------|----------|
| `journal_date` | date `YYYY-MM-DD` | Yes |
| `reference_number` | string | No |
| `source_type` | string | No |
| `source_id` | string | No |
| `narration` | string | Yes |
| `entry_type` | enum | No (default `MANUAL`) |
| `journal_lines` | array | Yes (min balanced lines) |
| `journal_lines[].account_id` | int | Yes |
| `journal_lines[].line_number` | int | Yes |
| `journal_lines[].description` | string | No |
| `journal_lines[].debit` | decimal ≥ 0 | No (default 0) |
| `journal_lines[].credit` | decimal ≥ 0 | No (default 0) |

**Output**

```json
{
  "success": true,
  "message": "Journal created successfully.",
  "data": {
    "id": 1,
    "journal_number": "JV-000001",
    "journal_date": "2026-07-13",
    "reference_number": "INV-1001",
    "source_type": "MANUAL",
    "source_id": null,
    "narration": "Cash sale",
    "status": "DRAFT",
    "entry_type": "MANUAL",
    "total_debit": "1000.00",
    "total_credit": "1000.00",
    "is_reversed": false,
    "posted_at": null,
    "journal_lines": [
      {
        "id": 1,
        "account_id": 1,
        "line_number": 1,
        "description": "Cash received",
        "debit": "1000.00",
        "credit": "0.00"
      },
      {
        "id": 2,
        "account_id": 2,
        "line_number": 2,
        "description": "Sales revenue",
        "debit": "0.00",
        "credit": "1000.00"
      }
    ]
  },
  "meta": {},
  "errors": []
}
```

---

### C2. List journals

- **Method / URL:** `GET /journals/`

**Query params:** `page`, `page_size`, `sort`, `order`, `search`, `status`, `entry_type`, `start_date`, `end_date`, `journal_date`, `reference_number`, `source_type`, `source_id`, `journal_number`

**cURL**

```bash
curl -s "{{BASE_URL}}/journals/?page=1&page_size=20&status=DRAFT&start_date=2026-07-01&end_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output:** paginated list of journal objects (same shape as create).

---

### C3. Get journal by ID

- **Method / URL:** `GET /journals/{journal_id}`

**cURL**

```bash
curl -s "{{BASE_URL}}/journals/1" \
  -H "X-API-Key: {{API_KEY}}"
```

---

### C4. Update journal (draft only)

- **Method / URL:** `PUT /journals/{journal_id}`

**cURL**

```bash
curl -s -X PUT "{{BASE_URL}}/journals/1" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: {{API_KEY}}" \
  -d '{
    "narration": "Cash sale - updated",
    "journal_date": "2026-07-13",
    "journal_lines": [
      {
        "account_id": 1,
        "line_number": 1,
        "description": "Cash",
        "debit": "1500.00",
        "credit": "0.00"
      },
      {
        "account_id": 2,
        "line_number": 2,
        "description": "Revenue",
        "debit": "0.00",
        "credit": "1500.00"
      }
    ]
  }'
```

---

### C5. Delete journal (draft only)

- **Method / URL:** `DELETE /journals/{journal_id}`

**cURL**

```bash
curl -s -X DELETE "{{BASE_URL}}/journals/1" \
  -H "X-API-Key: {{API_KEY}}"
```

---

### C6. Post journal to ledger

- **Method / URL:** `POST /journals/{journal_id}/post`
- **Body:** none  
- **Prerequisite:** balanced draft journal

**cURL**

```bash
curl -s -X POST "{{BASE_URL}}/journals/1/post" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output:** journal with `"status": "POSTED"` and `posted_at` set.

---

### C7. Reverse posted journal

- **Method / URL:** `POST /journals/{journal_id}/reverse`
- **Body:** none  
- **Prerequisite:** posted (not already reversed)

**cURL**

```bash
curl -s -X POST "{{BASE_URL}}/journals/1/reverse" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output:** reversal journal object (`status` typically `POSTED`, original marked reversed).

---

## D. Ledger

Common query params: `page`, `page_size`, `sort`, `order`, `search`, `start_date`, `end_date`

### D1. General ledger

`GET /ledger/general`

```bash
curl -s "{{BASE_URL}}/ledger/general?page=1&page_size=20&start_date=2026-07-01&end_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

### D2. Account ledger

`GET /ledger/account/{account_id}`

```bash
curl -s "{{BASE_URL}}/ledger/account/1?page=1&page_size=20" \
  -H "X-API-Key: {{API_KEY}}"
```

### D3. Cash ledger

`GET /ledger/cash`

```bash
curl -s "{{BASE_URL}}/ledger/cash?page=1" \
  -H "X-API-Key: {{API_KEY}}"
```

### D4. Bank ledger

`GET /ledger/bank`

```bash
curl -s "{{BASE_URL}}/ledger/bank?page=1" \
  -H "X-API-Key: {{API_KEY}}"
```

### D5. GST ledger

`GET /ledger/gst`

```bash
curl -s "{{BASE_URL}}/ledger/gst?page=1" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output (each ledger list item)**

```json
{
  "success": true,
  "message": "Ledger retrieved successfully.",
  "data": [
    {
      "id": 1,
      "journal_id": 1,
      "journal_line_id": 1,
      "account_id": 1,
      "posting_date": "2026-07-13",
      "debit": "1000.00",
      "credit": "0.00",
      "running_balance": "1000.00"
    }
  ],
  "meta": {
    "page": 1,
    "page_size": 20,
    "total_records": 1,
    "total_pages": 1
  },
  "errors": []
}
```

---

## E. Financial statements

Common query: `start_date`, `end_date` (`YYYY-MM-DD`).  
Balance sheet uses `end_date` as as-of date.

### E1. Trial balance

`GET /trial-balance/`

```bash
curl -s "{{BASE_URL}}/trial-balance/?start_date=2026-07-01&end_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output**

```json
{
  "success": true,
  "message": "Trial balance retrieved successfully.",
  "data": [
    {
      "account_id": 1,
      "account_code": "1000",
      "account_name": "Cash",
      "total_debit": "1000.00",
      "total_credit": "0.00"
    }
  ],
  "meta": {},
  "errors": []
}
```

---

### E2. Profit and loss

`GET /profit-and-loss/`

```bash
curl -s "{{BASE_URL}}/profit-and-loss/?start_date=2026-07-01&end_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output**

```json
{
  "success": true,
  "message": "Profit and loss retrieved successfully.",
  "data": {
    "revenue": [
      { "account_code": "4000", "account_name": "Sales", "amount": "1000.00" }
    ],
    "expenses": [
      { "account_code": "5000", "account_name": "Rent", "amount": "200.00" }
    ],
    "total_revenue": "1000.00",
    "total_expenses": "200.00",
    "net_profit": "800.00"
  },
  "meta": {},
  "errors": []
}
```

---

### E3. Balance sheet

`GET /balance-sheet/`

```bash
curl -s "{{BASE_URL}}/balance-sheet/?end_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output**

```json
{
  "success": true,
  "message": "Balance sheet retrieved successfully.",
  "data": {
    "assets": [
      { "account_code": "1000", "account_name": "Cash", "amount": "800.00" }
    ],
    "liabilities": [],
    "equity": [
      { "account_code": "3000", "account_name": "Capital", "amount": "0.00" }
    ],
    "total_assets": "800.00",
    "total_liabilities": "0.00",
    "total_equity": "800.00",
    "total_liabilities_and_equity": "800.00",
    "as_of_date": "2026-07-31",
    "is_balanced": true,
    "current_year_earnings": "800.00"
  },
  "meta": {},
  "errors": []
}
```

---

### E4. Cash flow

`GET /cash-flow/`

```bash
curl -s "{{BASE_URL}}/cash-flow/?start_date=2026-07-01&end_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output**

```json
{
  "success": true,
  "message": "Cash flow retrieved successfully.",
  "data": {
    "operating": {
      "category": "OPERATING",
      "items": [
        { "account_code": "1000", "account_name": "Cash", "amount": "1000.00" }
      ],
      "total": "1000.00"
    },
    "investing": { "category": "INVESTING", "items": [], "total": "0.00" },
    "financing": { "category": "FINANCING", "items": [], "total": "0.00" },
    "cash_inflows": "1000.00",
    "cash_outflows": "0.00",
    "net_cash_flow": "1000.00"
  },
  "meta": {},
  "errors": []
}
```

---

## F. Dashboard

### F1. Dashboard overview

`GET /dashboard/`

```bash
curl -s "{{BASE_URL}}/dashboard/" \
  -H "X-API-Key: {{API_KEY}}"
```

**Input:** none

**Output**

```json
{
  "success": true,
  "message": "Dashboard retrieved successfully.",
  "data": {
    "total_accounts": 25,
    "total_journal_entries": 10,
    "total_posted_journals": 8,
    "total_draft_journals": 2,
    "pending_journals": 2,
    "today_journals": 1,
    "monthly_journals": 5,
    "yearly_journals": 10,
    "monthly_revenue": "5000.00",
    "monthly_expenses": "1200.00",
    "yearly_revenue": "50000.00",
    "yearly_expenses": "15000.00",
    "total_debit": "50000.00",
    "total_credit": "50000.00",
    "cash_balance": "3800.00",
    "net_profit": "35000.00"
  },
  "meta": {},
  "errors": []
}
```

---

## G. Structured reports (JSON)

Common query params:  
`start_date`, `end_date`, `as_of_date`, `fiscal_year_id`, `accounting_period_id`, `account_id`, `account_ids` (comma-separated), `journal_status`, `account_type`, `entry_type`, `journal_number`, `reference_number`, `narration`, `search`, `period_preset` (`current_month` | `previous_month` | `current_year` | `custom`), `page`, `page_size`, `sort`, `order`, `stream`

### G1–G6

| Report | Method / URL |
|--------|----------------|
| Journal | `GET /reports/journal` |
| Ledger | `GET /reports/ledger` |
| Trial balance | `GET /reports/trial-balance` |
| Profit & loss | `GET /reports/profit-loss` |
| Balance sheet | `GET /reports/balance-sheet` |
| Cash flow | `GET /reports/cash-flow` |

**Example cURL**

```bash
curl -s "{{BASE_URL}}/reports/journal?start_date=2026-07-01&end_date=2026-07-31&period_preset=current_month" \
  -H "X-API-Key: {{API_KEY}}"
```

```bash
curl -s "{{BASE_URL}}/reports/ledger?account_id=1&start_date=2026-07-01&end_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

```bash
curl -s "{{BASE_URL}}/reports/trial-balance?start_date=2026-07-01&end_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

```bash
curl -s "{{BASE_URL}}/reports/profit-loss?start_date=2026-07-01&end_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

```bash
curl -s "{{BASE_URL}}/reports/balance-sheet?as_of_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

```bash
curl -s "{{BASE_URL}}/reports/cash-flow?start_date=2026-07-01&end_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output shape**

```json
{
  "success": true,
  "message": "Journal Report generated successfully.",
  "data": {},
  "meta": {},
  "errors": []
}
```

> `data` is the structured report payload for that report type (rows, totals, headers).

---

## H. Report exports (file download)

`report_name` must be one of:  
`journal` | `ledger` | `trial-balance` | `profit-loss` | `balance-sheet` | `cash-flow`

Same filter query params as section G. For CSV, `stream=true` enables streaming.

### H1. PDF

`GET /reports/export/pdf/{report_name}`

```bash
curl -s -o trial-balance.pdf \
  "{{BASE_URL}}/reports/export/pdf/trial-balance?start_date=2026-07-01&end_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output:** binary PDF (`Content-Type: application/pdf`)

### H2. Excel

`GET /reports/export/excel/{report_name}`

```bash
curl -s -o profit-loss.xlsx \
  "{{BASE_URL}}/reports/export/excel/profit-loss?start_date=2026-07-01&end_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output:** `.xlsx` file

### H3. CSV

`GET /reports/export/csv/{report_name}`

```bash
curl -s -o ledger.csv \
  "{{BASE_URL}}/reports/export/csv/ledger?account_id=1&start_date=2026-07-01&end_date=2026-07-31" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output:** CSV text file

---

## I. Audit logs

### I1. List audit logs

`GET /audit-logs/`

**Query:** `start_date`, `end_date`, `module`, `entity`, `record_id`, `action`, `request_id`, `user_id`, `search`, `sort`, `order`, `page`, `page_size`

```bash
curl -s "{{BASE_URL}}/audit-logs/?page=1&page_size=20&module=journal" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output item**

```json
{
  "id": 1,
  "module": "journal",
  "entity": "Journal",
  "record_id": 1,
  "action": "CREATE",
  "description": "Journal created",
  "old_values": null,
  "new_values": { "status": "DRAFT" },
  "user_id": null,
  "request_id": "abc-123",
  "ip_address": "127.0.0.1",
  "integrity_hash": "...",
  "created_at": "2026-07-13T10:00:00"
}
```

### I2. Export audit logs

```bash
curl -s -o audit-logs.pdf "{{BASE_URL}}/audit-logs/export/pdf" -H "X-API-Key: {{API_KEY}}"
curl -s -o audit-logs.xlsx "{{BASE_URL}}/audit-logs/export/excel" -H "X-API-Key: {{API_KEY}}"
curl -s -o audit-logs.csv "{{BASE_URL}}/audit-logs/export/csv" -H "X-API-Key: {{API_KEY}}"
```

### I3. By module / entity / action

```bash
curl -s "{{BASE_URL}}/audit-logs/module/journal" -H "X-API-Key: {{API_KEY}}"
curl -s "{{BASE_URL}}/audit-logs/entity/Journal" -H "X-API-Key: {{API_KEY}}"
curl -s "{{BASE_URL}}/audit-logs/action/CREATE" -H "X-API-Key: {{API_KEY}}"
```

### I4. Get by ID

```bash
curl -s "{{BASE_URL}}/audit-logs/1" -H "X-API-Key: {{API_KEY}}"
```

---

## J. File attachments

### J1. Upload attachment

`POST /attachments/{journal_id}`  
**Content-Type:** `multipart/form-data`  
**Status:** `201`

```bash
curl -s -X POST "{{BASE_URL}}/attachments/1" \
  -H "X-API-Key: {{API_KEY}}" \
  -F "file=@/path/to/invoice.pdf"
```

**Input:** form field `file` (required)

**Output**

```json
{
  "success": true,
  "message": "Attachment uploaded successfully.",
  "data": {
    "id": 1,
    "journal_id": 1,
    "file_name": "stored-uuid.pdf",
    "original_name": "invoice.pdf",
    "file_path": "uploads/...",
    "file_size": 12345,
    "mime_type": "application/pdf",
    "created_at": "2026-07-13T10:05:00"
  },
  "meta": {},
  "errors": []
}
```

### J2. List attachments

`GET /attachments/`

**Query:** `page`, `page_size`, `sort`, `order`, `search`, `journal_id`, `mime_type`, `extension`, `start_date`, `end_date`, `min_size`, `max_size`, `filename`

```bash
curl -s "{{BASE_URL}}/attachments/?journal_id=1" \
  -H "X-API-Key: {{API_KEY}}"
```

### J3. Download

`GET /attachments/{attachment_id}/download`

```bash
curl -s -o downloaded.pdf \
  "{{BASE_URL}}/attachments/1/download" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output:** raw file stream

### J4. Delete

`DELETE /attachments/{attachment_id}`

```bash
curl -s -X DELETE "{{BASE_URL}}/attachments/1" \
  -H "X-API-Key: {{API_KEY}}"
```

---

## K. Setup

### K1. Seed chart of accounts + Bizwy mappings

`POST /setup/seed-coa`  
**Body:** none (idempotent)

```bash
curl -s -X POST "{{BASE_URL}}/setup/seed-coa" \
  -H "X-API-Key: {{API_KEY}}"
```

**Output**

```json
{
  "success": true,
  "message": "Chart of accounts seed completed.",
  "data": {
    "accounts_created": 40,
    "accounts_skipped": 0,
    "mappings_created": 15,
    "mappings_skipped": 0,
    "already_seeded": false
  },
  "meta": {},
  "errors": []
}
```

---

## L. Bizwy integrations

> Requires valid Bizwy env settings (`BIZWY_*` in `.env`).  
> Prefer full paths; alias paths are for mobile/Bizwy clients.

### L1. Sync expenses → ledger

| Full path | Alias |
|-----------|--------|
| `POST /api/v1/integrations/expenses/sync` | `POST /expenses/sync` |

```bash
curl -s -X POST "{{BASE_URL}}/api/v1/integrations/expenses/sync" \
  -H "X-API-Key: {{API_KEY}}"
```

**Input:** none

**Output**

```json
{
  "success": true,
  "message": "Expense synchronization completed.",
  "data": {
    "total": 10,
    "processed": 8,
    "skipped": 1,
    "failed": 1,
    "errors": ["Expense 99: mapping not found"]
  },
  "meta": {},
  "errors": []
}
```

---

### L2. Sync orders → ledger

| Full path | Alias |
|-----------|--------|
| `POST /api/v1/integrations/orders/sync` | `POST /orders/sync` |

```bash
curl -s -X POST "{{BASE_URL}}/api/v1/integrations/orders/sync" \
  -H "X-API-Key: {{API_KEY}}"
```

**Input:** none

**Output**

```json
{
  "success": true,
  "message": "Order synchronization completed.",
  "data": {
    "total": 5,
    "processed": 5,
    "skipped": 0,
    "failed": 0,
    "errors": []
  },
  "meta": {},
  "errors": []
}
```

---

### L3. Create & confirm Bizwy order (manual)

| Full path | Alias |
|-----------|--------|
| `POST /api/v1/integrations/orders/manual` | `POST /orders/manual` |

**Content-Type:** `multipart/form-data` or `application/x-www-form-urlencoded`

| Field | Required | Default |
|-------|----------|---------|
| `product_id` | **Yes** | — |
| `product_quantity` | No | `1` |
| `payment_mode_id` | No | `1` |
| `payment_reference` | No | null |
| `loggedin_user_id` | No | `BIZWY_USER_ID` |
| `company_id` | No | `BIZWY_COMPANY_ID` |
| `branch_id` | No | `BIZWY_BRANCH_ID` |
| `lob_id` | No | `BIZWY_LOB_ID` |
| `customer_id` | No | same as user |
| `executive_id` | No | same as user |

**cURL**

```bash
curl -s -X POST "{{BASE_URL}}/api/v1/integrations/orders/manual" \
  -H "X-API-Key: {{API_KEY}}" \
  -F "product_id=101" \
  -F "product_quantity=2" \
  -F "payment_mode_id=1" \
  -F "payment_reference=UPI-REF-001" \
  -F "loggedin_user_id=3489" \
  -F "company_id=2" \
  -F "branch_id=18" \
  -F "lob_id=1" \
  -F "customer_id=3489" \
  -F "executive_id=3489"
```

**Output**

```json
{
  "success": true,
  "message": "Order confirmed on Bizwy.",
  "data": {
    "error_flag": false,
    "error_message": "",
    "data": {
      "order_id": 12345,
      "company_id": 2,
      "loggedin_user_id": 3489,
      "executive_id": 3489,
      "branch_id": 18,
      "lob_id": 1,
      "customer_id": 3489,
      "product_id": 101,
      "product_quantity": 2,
      "payment_mode_id": 1,
      "journal_id": 10,
      "sync_status": "SYNCED",
      "outcome": "CREATED",
      "bizwy_response": {}
    }
  },
  "meta": {},
  "errors": []
}
```

---

## M. Metrics (optional)

`GET /metrics` — Prometheus text (enabled when `METRICS_ENABLED=true`)

```bash
curl -s "{{BASE_URL}}/metrics"
```

---

# Suggested Postman test order

1. `GET /health/ready` — confirm DB  
2. `POST /setup/seed-coa` — seed accounts (if empty)  
3. `GET /chart-of-accounts/` — note account IDs  
4. `POST /journals/` — create balanced draft  
5. `POST /journals/{id}/post` — post to ledger  
6. `GET /ledger/general` — verify postings  
7. `GET /trial-balance/`, `/profit-and-loss/`, `/balance-sheet/`, `/cash-flow/`  
8. `GET /dashboard/`  
9. `GET /reports/*` and `/reports/export/*`  
10. `POST /attachments/{journal_id}` — upload file  
11. `GET /audit-logs/`  
12. (Optional) Bizwy `expenses/sync`, `orders/sync`, `orders/manual`

---

# Quick endpoint index

| # | Method | Endpoint |
|---|--------|----------|
| 1 | GET | `/` |
| 2 | GET | `/health/` |
| 3 | GET | `/health/live` |
| 4 | GET | `/health/ready` |
| 5 | POST | `/chart-of-accounts/` |
| 6 | GET | `/chart-of-accounts/` |
| 7 | GET | `/chart-of-accounts/{id}` |
| 8 | PUT | `/chart-of-accounts/{id}` |
| 9 | DELETE | `/chart-of-accounts/{id}` |
| 10 | POST | `/journals/` |
| 11 | GET | `/journals/` |
| 12 | GET | `/journals/{id}` |
| 13 | PUT | `/journals/{id}` |
| 14 | DELETE | `/journals/{id}` |
| 15 | POST | `/journals/{id}/post` |
| 16 | POST | `/journals/{id}/reverse` |
| 17 | GET | `/ledger/general` |
| 18 | GET | `/ledger/account/{id}` |
| 19 | GET | `/ledger/cash` |
| 20 | GET | `/ledger/bank` |
| 21 | GET | `/ledger/gst` |
| 22 | GET | `/trial-balance/` |
| 23 | GET | `/profit-and-loss/` |
| 24 | GET | `/balance-sheet/` |
| 25 | GET | `/cash-flow/` |
| 26 | GET | `/dashboard/` |
| 27 | GET | `/reports/journal` |
| 28 | GET | `/reports/ledger` |
| 29 | GET | `/reports/trial-balance` |
| 30 | GET | `/reports/profit-loss` |
| 31 | GET | `/reports/balance-sheet` |
| 32 | GET | `/reports/cash-flow` |
| 33 | GET | `/reports/export/pdf/{name}` |
| 34 | GET | `/reports/export/excel/{name}` |
| 35 | GET | `/reports/export/csv/{name}` |
| 36 | GET | `/audit-logs/` |
| 37 | GET | `/audit-logs/export/pdf` |
| 38 | GET | `/audit-logs/export/excel` |
| 39 | GET | `/audit-logs/export/csv` |
| 40 | GET | `/audit-logs/module/{module}` |
| 41 | GET | `/audit-logs/entity/{entity}` |
| 42 | GET | `/audit-logs/action/{action}` |
| 43 | GET | `/audit-logs/{id}` |
| 44 | POST | `/attachments/{journal_id}` |
| 45 | GET | `/attachments/` |
| 46 | GET | `/attachments/{id}/download` |
| 47 | DELETE | `/attachments/{id}` |
| 48 | POST | `/setup/seed-coa` |
| 49 | POST | `/api/v1/integrations/expenses/sync` |
| 50 | POST | `/expenses/sync` (alias) |
| 51 | POST | `/api/v1/integrations/orders/sync` |
| 52 | POST | `/orders/sync` (alias) |
| 53 | POST | `/api/v1/integrations/orders/manual` |
| 54 | POST | `/orders/manual` (alias) |
| 55 | GET | `/metrics` |

---

**Notes for Sir / reviewer**

- All JSON responses use a uniform `{ success, message, data, meta, errors }` envelope.  
- Journals must be **balanced** (total debit = total credit) before posting.  
- Only **DRAFT** journals can be updated/deleted; only **POSTED** journals can be reversed.  
- Live OpenAPI is available at `/docs` for interactive Postman-style testing in the browser.  
- Sample `data` values above are illustrative; IDs and amounts depend on seeded DB state.
