#!/bin/bash
# Smoke test all API endpoints after CDK deployment + seeding.
# Usage: bash scripts/test_apis.sh
# Requires: jq, curl, AWS CLI

set -e

# ── Get API URL from CDK outputs ─────────────────────────────────────────────
API_URL=$(aws cloudformation describe-stacks \
  --stack-name PatientMgmtApi \
  --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" \
  --output text 2>/dev/null)

if [ -z "$API_URL" ]; then
  echo "❌ Could not find API URL. Make sure 'cdk deploy --all' succeeded."
  exit 1
fi

API_URL="${API_URL%/}"  # strip trailing slash
echo "🔗 API URL: $API_URL"
echo ""

PASS=0
FAIL=0

check() {
  local name="$1"
  local expected_status="$2"
  local actual_status="$3"
  local body="$4"

  if [ "$actual_status" -eq "$expected_status" ]; then
    echo "  ✅ $name (HTTP $actual_status)"
    PASS=$((PASS + 1))
  else
    echo "  ❌ $name — expected HTTP $expected_status, got $actual_status"
    echo "     Response: $body"
    FAIL=$((FAIL + 1))
  fi
}

# ── Test: GET /patients?email= (known patient) ────────────────────────────────
echo "── Patient endpoints ───────────────────────────────"
RESP=$(curl -s -w "\n%{http_code}" "$API_URL/patients?email=jane.smith@example.com")
BODY=$(echo "$RESP" | head -1)
STATUS=$(echo "$RESP" | tail -1)
check "GET /patients?email=jane.smith@example.com" 200 "$STATUS" "$BODY"

# ── Test: GET /patients?email= (unknown patient) ──────────────────────────────
RESP=$(curl -s -w "\n%{http_code}" "$API_URL/patients?email=nobody@nowhere.com")
BODY=$(echo "$RESP" | head -1)
STATUS=$(echo "$RESP" | tail -1)
check "GET /patients?email=nobody@nowhere.com (not found)" 200 "$STATUS" "$BODY"

# ── Test: POST /patients ───────────────────────────────────────────────────────
RESP=$(curl -s -w "\n%{http_code}" -X POST "$API_URL/patients" \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Test",
    "last_name": "Patient",
    "email": "test.patient.smoke@example.com",
    "date_of_birth": "1990-01-01",
    "phone": "555-9999"
  }')
BODY=$(echo "$RESP" | head -1)
STATUS=$(echo "$RESP" | tail -1)
check "POST /patients (create new)" 201 "$STATUS" "$BODY"

# Extract new patient ID for later
NEW_PATIENT_ID=$(echo "$BODY" | python3 -c "import sys,json; print(json.load(sys.stdin).get('patient_id',''))" 2>/dev/null || echo "")

# ── Test: POST /patients duplicate ────────────────────────────────────────────
RESP=$(curl -s -w "\n%{http_code}" -X POST "$API_URL/patients" \
  -H "Content-Type: application/json" \
  -d '{"first_name":"Test","last_name":"Patient","email":"test.patient.smoke@example.com","date_of_birth":"1990-01-01","phone":"555-9999"}')
STATUS=$(echo "$RESP" | tail -1)
check "POST /patients (duplicate — expect 409)" 409 "$STATUS"

echo ""
echo "── Provider / availability endpoints ───────────────"
# ── Test: GET /providers/{id}/availability ────────────────────────────────────
TOMORROW=$(date -d "+1 day" +%Y-%m-%d 2>/dev/null || date -v+1d +%Y-%m-%d)
RESP=$(curl -s -w "\n%{http_code}" "$API_URL/providers/provider-001/availability?date=$TOMORROW")
BODY=$(echo "$RESP" | head -1)
STATUS=$(echo "$RESP" | tail -1)
check "GET /providers/provider-001/availability?date=$TOMORROW" 200 "$STATUS" "$BODY"

echo ""
echo "── Appointment endpoints ────────────────────────────"
# ── Test: GET /appointments?patient_id= ──────────────────────────────────────
PATIENT_1_ID=$(aws dynamodb query \
  --table-name patients \
  --index-name email-index \
  --key-condition-expression "email = :e" \
  --expression-attribute-values '{":e":{"S":"jane.smith@example.com"}}' \
  --query "Items[0].patient_id.S" --output text 2>/dev/null || echo "")

if [ -n "$PATIENT_1_ID" ]; then
  RESP=$(curl -s -w "\n%{http_code}" "$API_URL/appointments?patient_id=$PATIENT_1_ID")
  STATUS=$(echo "$RESP" | tail -1)
  check "GET /appointments?patient_id=$PATIENT_1_ID" 200 "$STATUS"
else
  echo "  ⚠️  Skipping appointment lookup — could not resolve patient ID. Run seed_data.py first."
fi

echo ""
echo "── Prescription endpoints ───────────────────────────"
if [ -n "$PATIENT_1_ID" ]; then
  RESP=$(curl -s -w "\n%{http_code}" "$API_URL/prescriptions?patient_id=$PATIENT_1_ID")
  BODY=$(echo "$RESP" | head -1)
  STATUS=$(echo "$RESP" | tail -1)
  check "GET /prescriptions?patient_id=$PATIENT_1_ID" 200 "$STATUS" "$BODY"

  # Extract first active prescription ID
  RX_ID=$(echo "$BODY" | python3 -c "
import sys,json
data = json.load(sys.stdin)
active = [p for p in data.get('prescriptions',[]) if p.get('status')=='active' and int(p.get('refills_remaining',0))>0]
print(active[0]['prescription_id'] if active else '')
" 2>/dev/null || echo "")

  if [ -n "$RX_ID" ]; then
    RESP=$(curl -s -w "\n%{http_code}" "$API_URL/prescriptions/$RX_ID")
    STATUS=$(echo "$RESP" | tail -1)
    check "GET /prescriptions/$RX_ID" 200 "$STATUS"
  fi
fi

echo ""
echo "────────────────────────────────────────────────────"
echo "Results: $PASS passed, $FAIL failed"
echo ""

if [ "$FAIL" -gt 0 ]; then
  echo "⚠️  Some tests failed. Check CloudWatch logs:"
  echo "    aws logs tail /aws/lambda/PatientMgmtApi-PatientHandler --follow"
  exit 1
else
  echo "🎉 All tests passed! APIs are ready for Quick Flows."
fi
