#!/usr/bin/env bash
# Expense + Accounting API smoke test
set -uo pipefail

BASE_URL="${BASE_URL:-http://localhost:8000}"
PASS=0
FAIL=0
TS=$(date +%s)

log_section() { echo ""; echo ">> $1"; }

check() {
  local name="$1" method="$2" url="$3" expect="${4:-200}" body="${5:-}" extra_headers="${6:-}"
  local http code resp ok=0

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

  if [[ "$code" == "$expect" ]]; then
    if echo "$resp" | python3 -c "import sys,json; d=json.load(sys.stdin); sys.exit(0 if d.get('success', True) else 1)" 2>/dev/null; then
      ok=1
    fi
  fi

  if [[ "$ok" == "1" ]]; then
    PASS=$((PASS + 1))
    echo "  PASS  $method $url  ($code) — $name"
  else
    FAIL=$((FAIL + 1))
    echo "  FAIL  $method $url  ($code) — $name"
    echo "$resp" | python3 -m json.tool 2>/dev/null | head -20 || echo "$resp" | head -5
  fi
  LAST_RESP="$resp"
  LAST_CODE="$code"
}

echo "=============================================="
echo " Expense + Accounting API Test"
echo " Base URL: $BASE_URL"
echo " Timestamp: $TS"
echo "=============================================="

# --- Health ---
log_section "Health"
check "health" GET "$BASE_URL/health/"
check "ready" GET "$BASE_URL/health/ready"

# --- Chart of Accounts (expense-related accounts) ---
log_section "Chart of Accounts — expense setup"
check "create travel expense account" POST "$BASE_URL/chart-of-accounts/" '200' "{
  \"account_code\": \"EXP-${TS}-TRAVEL\",
  \"account_name\": \"Travel & Transportation Expense\",
  \"account_type\": \"EXPENSE\",
  \"normal_balance\": \"DEBIT\",
  \"allow_posting\": true,
  \"is_active\": true,
  \"status\": \"ACTIVE\"
}"
TRAVEL_EXP_ID=$(echo "$LAST_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

check "create meals expense account" POST "$BASE_URL/chart-of-accounts/" '200' "{
  \"account_code\": \"EXP-${TS}-MEALS\",
  \"account_name\": \"Meals & Entertainment Expense\",
  \"account_type\": \"EXPENSE\",
  \"normal_balance\": \"DEBIT\",
  \"allow_posting\": true,
  \"is_active\": true,
  \"status\": \"ACTIVE\"
}"
MEALS_EXP_ID=$(echo "$LAST_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

check "create UPI cash account" POST "$BASE_URL/chart-of-accounts/" '200' "{
  \"account_code\": \"AST-${TS}-UPI\",
  \"account_name\": \"UPI Payment Account\",
  \"account_type\": \"ASSET\",
  \"normal_balance\": \"DEBIT\",
  \"allow_posting\": true,
  \"is_active\": true,
  \"status\": \"ACTIVE\",
  \"cash_flow_category\": \"OPERATING\"
}"
UPI_CASH_ID=$(echo "$LAST_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

check "list expense-type accounts" GET "$BASE_URL/chart-of-accounts/?account_type=EXPENSE&page=1&page_size=10"
check "get travel expense account" GET "$BASE_URL/chart-of-accounts/${TRAVEL_EXP_ID}"
check "update meals expense account" PUT "$BASE_URL/chart-of-accounts/${MEALS_EXP_ID}" '200' '{"description":"Updated via API test"}'

# --- Manual expense journal (simulates accounting side) ---
log_section "Journals — manual expense entry"
check "create expense journal" POST "$BASE_URL/journals/" '200' "{
  \"journal_date\": \"2026-06-30\",
  \"reference_number\": \"EXP-MANUAL-${TS}\",
  \"narration\": \"Random office supplies expense\",
  \"entry_type\": \"MANUAL\",
  \"journal_lines\": [
    {\"account_id\": ${MEALS_EXP_ID}, \"line_number\": 1, \"description\": \"Office supplies\", \"debit\": \"275.50\", \"credit\": \"0.00\"},
    {\"account_id\": ${UPI_CASH_ID}, \"line_number\": 2, \"description\": \"UPI payment\", \"debit\": \"0.00\", \"credit\": \"275.50\"}
  ]
}" "Idempotency-Key: exp-test-${TS}"
JOURNAL_ID=$(echo "$LAST_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

check "list draft journals" GET "$BASE_URL/journals/?status=DRAFT&entry_type=MANUAL&page=1"
check "get expense journal" GET "$BASE_URL/journals/${JOURNAL_ID}"
check "post expense journal" POST "$BASE_URL/journals/${JOURNAL_ID}/post"

# --- Bizwy Expense Sync (integration) ---
log_section "Bizwy Expense Integration"
check "sync expenses to ledger" POST "$BASE_URL/api/v1/integrations/expenses/sync"

SYNC_TOTAL=$(echo "$LAST_RESP" | python3 -c "import sys,json; d=json.load(sys.stdin).get('data',{}); print(d.get('total',0))" 2>/dev/null || echo "?")
SYNC_PROCESSED=$(echo "$LAST_RESP" | python3 -c "import sys,json; d=json.load(sys.stdin).get('data',{}); print(d.get('processed',0))" 2>/dev/null || echo "?")
echo "       Sync summary: total=$SYNC_TOTAL processed=$SYNC_PROCESSED"

# --- Ledger (verify expense postings) ---
log_section "Ledger — expense postings"
check "general ledger" GET "$BASE_URL/ledger/general?start_date=2026-01-01&end_date=2026-12-31&page=1&page_size=20"
check "travel expense account ledger" GET "$BASE_URL/ledger/account/${TRAVEL_EXP_ID}?start_date=2026-01-01&end_date=2026-12-31"
check "meals expense account ledger" GET "$BASE_URL/ledger/account/${MEALS_EXP_ID}?start_date=2026-01-01&end_date=2026-12-31"
check "UPI cash ledger" GET "$BASE_URL/ledger/cash?start_date=2026-01-01&end_date=2026-12-31"
check "gst ledger" GET "$BASE_URL/ledger/gst?start_date=2026-01-01&end_date=2026-12-31"

# --- Financial statements (expense impact) ---
log_section "Financial Statements"
check "trial balance" GET "$BASE_URL/trial-balance/?start_date=2026-01-01&end_date=2026-12-31"
check "profit and loss" GET "$BASE_URL/profit-and-loss/?start_date=2026-01-01&end_date=2026-12-31"
check "balance sheet" GET "$BASE_URL/balance-sheet/?start_date=2026-01-01&end_date=2026-12-31"

# --- Reports ---
log_section "Reports — expense data"
check "journal report" GET "$BASE_URL/reports/journal?start_date=2026-01-01&end_date=2026-12-31&journal_status=POSTED"
check "ledger report" GET "$BASE_URL/reports/ledger?account_ids=${MEALS_EXP_ID},${TRAVEL_EXP_ID}&start_date=2026-01-01&end_date=2026-12-31"
check "profit-loss report" GET "$BASE_URL/reports/profit-loss?start_date=2026-01-01&end_date=2026-12-31"

# --- Dashboard ---
log_section "Dashboard"
check "dashboard overview" GET "$BASE_URL/dashboard/"

# --- Audit logs (expense journal activity) ---
log_section "Audit Logs"
check "list audit logs" GET "$BASE_URL/audit-logs/?page=1&page_size=5"
check "audit by module journal" GET "$BASE_URL/audit-logs/module/journal?page=1"

TOTAL=$((PASS + FAIL))
echo ""
echo "=============================================="
echo " Results: $PASS / $TOTAL passed"
if [[ "$FAIL" -gt 0 ]]; then
  echo " Failed:  $FAIL"
  exit 1
fi
echo " All expense + accounting APIs OK"
echo "=============================================="
