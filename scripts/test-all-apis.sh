#!/usr/bin/env bash
# Full API smoke test — run while server is up at http://localhost:8000
set -uo pipefail

BASE_URL="${BASE_URL:-http://localhost:8000}"
PASS=0
FAIL=0
RESULTS=()

log() { echo "$@"; }

check() {
  local name="$1" method="$2" url="$3" expect="${4:-200}" body="${5:-}" extra_headers="${6:-}"
  local tmp http code
  tmp=$(mktemp)
  if [[ -n "$body" ]]; then
    if [[ -n "$extra_headers" ]]; then
      http=$(curl -s -w "\n%{http_code}" -X "$method" "$url" \
        -H "Content-Type: application/json" \
        -H "$extra_headers" \
        -d "$body")
    else
      http=$(curl -s -w "\n%{http_code}" -X "$method" "$url" \
        -H "Content-Type: application/json" \
        -d "$body")
    fi
  elif [[ "$method" == "POST" || "$method" == "PUT" || "$method" == "DELETE" ]]; then
    http=$(curl -s -w "\n%{http_code}" -X "$method" "$url")
  else
    http=$(curl -s -w "\n%{http_code}" "$url")
  fi
  code=$(echo "$http" | tail -1)
  resp=$(echo "$http" | sed '$d')
  echo "$resp" > "$tmp"

  local ok=0
  if [[ "$code" == "$expect" ]]; then
    if echo "$resp" | python3 -c "import sys,json; d=json.load(sys.stdin); sys.exit(0 if d.get('success', True) or '$expect'!='200' else 1)" 2>/dev/null; then
      ok=1
    elif [[ "$expect" != "200" ]]; then
      ok=1
    fi
  fi

  if [[ "$ok" == "1" ]]; then
    PASS=$((PASS + 1))
    RESULTS+=("PASS  $method $url [$code]")
    echo "  PASS  $method $url  ($code)"
  else
    FAIL=$((FAIL + 1))
    RESULTS+=("FAIL  $method $url [$code]")
    echo "  FAIL  $method $url  ($code)"
    echo "$resp" | python3 -m json.tool 2>/dev/null | head -15 || echo "$resp" | head -5
  fi
  rm -f "$tmp"
  LAST_RESP="$resp"
  LAST_CODE="$code"
}

check_file() {
  local name="$1" method="$2" url="$3" file="$4" expect="${5:-200}"
  local http code resp
  http=$(curl -s -w "\n%{http_code}" -X "$method" "$url" -F "file=@${file}")
  code=$(echo "$http" | tail -1)
  resp=$(echo "$http" | sed '$d')
  if [[ "$code" == "$expect" ]] && echo "$resp" | python3 -c "import sys,json; d=json.load(sys.stdin); sys.exit(0 if d.get('success') else 1)" 2>/dev/null; then
    PASS=$((PASS + 1))
    echo "  PASS  $method $url  ($code)"
  else
    FAIL=$((FAIL + 1))
    echo "  FAIL  $method $url  ($code)"
    echo "$resp" | head -5
  fi
  LAST_RESP="$resp"
}

check_download() {
  local name="$1" url="$2" expect="${3:-200}"
  local code
  code=$(curl -s -o /dev/null -w "%{http_code}" "$url")
  if [[ "$code" == "$expect" ]]; then
    PASS=$((PASS + 1))
    echo "  PASS  GET $url  ($code)"
  else
    FAIL=$((FAIL + 1))
    echo "  FAIL  GET $url  ($code)"
  fi
}

extract_id() {
  echo "$LAST_RESP" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('data',{}).get('id',''))" 2>/dev/null
}

echo "=============================================="
echo " Accounting Engine — Full API Test"
echo " Base URL: $BASE_URL"
echo "=============================================="

# --- Root & Metrics ---
echo ""
echo ">> Root & Metrics"
check "root" GET "$BASE_URL/"
check "metrics" GET "$BASE_URL/metrics"

# --- Health ---
echo ""
echo ">> Health"
check "health" GET "$BASE_URL/health/"
check "live" GET "$BASE_URL/health/live"
check "ready" GET "$BASE_URL/health/ready"

# --- Chart of Accounts ---
echo ""
echo ">> Chart of Accounts"
TS=$(date +%s)
check "create cash" POST "$BASE_URL/chart-of-accounts/" '200' "{
  \"account_code\": \"TST-${TS}-1000\",
  \"account_name\": \"Test Cash\",
  \"account_type\": \"ASSET\",
  \"normal_balance\": \"DEBIT\",
  \"description\": \"API test cash account\",
  \"allow_posting\": true,
  \"is_active\": true,
  \"status\": \"ACTIVE\",
  \"cash_flow_category\": \"OPERATING\"
}"
CASH_ID=$(echo "$LAST_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

check "create expense" POST "$BASE_URL/chart-of-accounts/" '200' "{
  \"account_code\": \"TST-${TS}-5000\",
  \"account_name\": \"Test Office Expense\",
  \"account_type\": \"EXPENSE\",
  \"normal_balance\": \"DEBIT\",
  \"allow_posting\": true,
  \"is_active\": true,
  \"status\": \"ACTIVE\"
}"
EXPENSE_ID=$(echo "$LAST_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

check "list accounts" GET "$BASE_URL/chart-of-accounts/?page=1&page_size=5"
check "get account" GET "$BASE_URL/chart-of-accounts/${CASH_ID}"
check "update account" PUT "$BASE_URL/chart-of-accounts/${CASH_ID}" '200' '{"account_name":"Test Cash Updated"}'

# --- Journals ---
echo ""
echo ">> Journals"
check "create journal" POST "$BASE_URL/journals/" '200' "{
  \"journal_date\": \"2026-06-30\",
  \"reference_number\": \"TST-${TS}\",
  \"narration\": \"API test journal entry\",
  \"entry_type\": \"MANUAL\",
  \"journal_lines\": [
    {\"account_id\": ${EXPENSE_ID}, \"line_number\": 1, \"description\": \"Expense\", \"debit\": \"150.00\", \"credit\": \"0.00\"},
    {\"account_id\": ${CASH_ID}, \"line_number\": 2, \"description\": \"Cash payment\", \"debit\": \"0.00\", \"credit\": \"150.00\"}
  ]
}" "Idempotency-Key: test-journal-${TS}"
JOURNAL_ID=$(echo "$LAST_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

check "list journals" GET "$BASE_URL/journals/?page=1&status=DRAFT"
check "get journal" GET "$BASE_URL/journals/${JOURNAL_ID}"
check "update journal" PUT "$BASE_URL/journals/${JOURNAL_ID}" '200' "{
  \"narration\": \"Updated API test journal\",
  \"journal_lines\": [
    {\"account_id\": ${EXPENSE_ID}, \"line_number\": 1, \"debit\": \"200.00\", \"credit\": \"0.00\"},
    {\"account_id\": ${CASH_ID}, \"line_number\": 2, \"debit\": \"0.00\", \"credit\": \"200.00\"}
  ]
}"
check "post journal" POST "$BASE_URL/journals/${JOURNAL_ID}/post"

# --- Attachments ---
echo ""
echo ">> Attachments"
TEST_FILE="/tmp/api-test-receipt-${TS}.txt"
echo "Test receipt content ${TS}" > "$TEST_FILE"
check_file "upload" POST "$BASE_URL/attachments/${JOURNAL_ID}" "$TEST_FILE"
ATTACH_ID=$(echo "$LAST_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
check "list attachments" GET "$BASE_URL/attachments/?journal_id=${JOURNAL_ID}"
check_download "download" "$BASE_URL/attachments/${ATTACH_ID}/download"

# --- Ledger ---
echo ""
echo ">> Ledger"
check "general ledger" GET "$BASE_URL/ledger/general?start_date=2026-01-01&end_date=2026-12-31&page=1"
check "account ledger" GET "$BASE_URL/ledger/account/${CASH_ID}?start_date=2026-01-01&end_date=2026-12-31"
check "cash ledger" GET "$BASE_URL/ledger/cash?start_date=2026-01-01&end_date=2026-12-31"
check "bank ledger" GET "$BASE_URL/ledger/bank?start_date=2026-01-01&end_date=2026-12-31"
check "gst ledger" GET "$BASE_URL/ledger/gst?start_date=2026-01-01&end_date=2026-12-31"

# --- Financial Statements ---
echo ""
echo ">> Financial Statements"
check "trial balance" GET "$BASE_URL/trial-balance/?start_date=2026-01-01&end_date=2026-12-31"
check "profit and loss" GET "$BASE_URL/profit-and-loss/?start_date=2026-01-01&end_date=2026-12-31"
check "balance sheet" GET "$BASE_URL/balance-sheet/?start_date=2026-01-01&end_date=2026-12-31"
check "cash flow" GET "$BASE_URL/cash-flow/?start_date=2026-01-01&end_date=2026-12-31"

# --- Dashboard ---
echo ""
echo ">> Dashboard"
check "dashboard" GET "$BASE_URL/dashboard/"

# --- Reports ---
echo ""
echo ">> Reports"
check "report journal" GET "$BASE_URL/reports/journal?start_date=2026-01-01&end_date=2026-12-31"
check "report ledger" GET "$BASE_URL/reports/ledger?account_ids=${CASH_ID}&start_date=2026-01-01&end_date=2026-12-31"
check "report trial balance" GET "$BASE_URL/reports/trial-balance?period_preset=current_month"
check "report profit loss" GET "$BASE_URL/reports/profit-loss?start_date=2026-01-01&end_date=2026-12-31"
check "report balance sheet" GET "$BASE_URL/reports/balance-sheet?as_of_date=2026-06-30"
check "report cash flow" GET "$BASE_URL/reports/cash-flow?start_date=2026-01-01&end_date=2026-12-31"

# --- Report Exports ---
echo ""
echo ">> Report Exports"
check_download "export pdf" "$BASE_URL/reports/export/pdf/trial-balance?start_date=2026-01-01&end_date=2026-12-31"
check_download "export excel" "$BASE_URL/reports/export/excel/journal?start_date=2026-01-01&end_date=2026-12-31"
check_download "export csv" "$BASE_URL/reports/export/csv/ledger?start_date=2026-01-01&end_date=2026-12-31"

# --- Audit Logs ---
echo ""
echo ">> Audit Logs"
check "list audit logs" GET "$BASE_URL/audit-logs/?page=1&page_size=5"
check "audit by module" GET "$BASE_URL/audit-logs/module/journal?page=1"
check "audit by entity" GET "$BASE_URL/audit-logs/entity/Journal?page=1"
check "audit by action" GET "$BASE_URL/audit-logs/action/CREATE?page=1"
AUDIT_ID=$(curl -s "$BASE_URL/audit-logs/?page=1&page_size=1" | python3 -c "import sys,json; d=json.load(sys.stdin); items=d.get('data',[]); print(items[0]['id'] if items else '')" 2>/dev/null)
if [[ -n "$AUDIT_ID" ]]; then
  check "get audit log" GET "$BASE_URL/audit-logs/${AUDIT_ID}"
fi
check_download "audit export pdf" "$BASE_URL/audit-logs/export/pdf?start_date=2026-01-01&end_date=2026-12-31"
check_download "audit export excel" "$BASE_URL/audit-logs/export/excel?start_date=2026-01-01&end_date=2026-12-31"
check_download "audit export csv" "$BASE_URL/audit-logs/export/csv?start_date=2026-01-01&end_date=2026-12-31"

# --- Journal reverse ---
echo ""
echo ">> Journal Reverse"
check "reverse journal" POST "$BASE_URL/journals/${JOURNAL_ID}/reverse"

# --- Cleanup (optional deletes) ---
echo ""
echo ">> Cleanup"
check "delete attachment" DELETE "$BASE_URL/attachments/${ATTACH_ID}"
# Cannot delete posted journal or accounts with entries — skip delete journal/accounts

TOTAL=$((PASS + FAIL))
echo ""
echo "=============================================="
echo " Results: $PASS / $TOTAL passed"
if [[ "$FAIL" -gt 0 ]]; then
  echo " Failed:  $FAIL"
  exit 1
fi
echo " All APIs OK"
echo "=============================================="
rm -f "$TEST_FILE"
