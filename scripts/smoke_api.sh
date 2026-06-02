#!/usr/bin/env bash
set -euo pipefail
BASE=${BASE:-http://localhost:8000}

json_post() { curl -fsS -X POST "$BASE$1" -H 'content-type: application/json' ${3:+-H "Authorization: Bearer $3"} -d "$2"; }
json_get() { curl -fsS "$BASE$1" ${2:+-H "Authorization: Bearer $2"}; }
json_patch() { curl -fsS -X PATCH "$BASE$1" -H 'content-type: application/json' -H "Authorization: Bearer $3" -d "$2"; }

echo "[1] health"; json_get "/api/health" "" >/dev/null
echo "[2] public tariffs"; json_get "/api/public/tariffs" "" >/dev/null
login() { json_post "/api/auth/login" "{\"email\":\"$1\",\"password\":\"$2\"}" "" | sed -n 's/.*"access_token":"\([^"]*\)".*/\1/p'; }

echo "[3] logins"
ADMIN=$(login admin@isp.local admin); OP=$(login operator@isp.local operator); ENG=$(login engineer@isp.local engineer); SUB=$(login ivanov@isp.local ivanov)
test -n "$ADMIN" && test -n "$OP" && test -n "$ENG" && test -n "$SUB"

echo "[4] customers"; json_get "/api/customers?limit=5" "$OP" >/dev/null
echo "[5] create customer"
json_post "/api/customers" "{\"customer_type\":\"individual\",\"full_name\":\"Тестовый Абонент Smoke\",\"phone\":\"+7-999-$RANDOM\",\"email\":\"smoke$RANDOM@ispnet-demo.ru\",\"address\":\"Москва, тестовый адрес\"}" "$OP" >/dev/null

echo "[6] billing"; json_get "/api/billing/invoices?limit=5" "$OP" >/dev/null
echo "[7] portal"; json_get "/api/portal/me" "$SUB" >/dev/null
echo "SMOKE OK"
