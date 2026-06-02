#!/usr/bin/env bash
set -euo pipefail
DB_CONTAINER=${DB_CONTAINER:-ispnet_pg}
DB_USER=${DB_USER:-isp}
DB_NAME=${DB_NAME:-ispdb}
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

apply_sql() {
  local label="$1"
  local file="$2"
  echo "==> ${label}: ${file}"
  docker exec -i "$DB_CONTAINER" psql -v ON_ERROR_STOP=1 -U "$DB_USER" -d "$DB_NAME" < "$ROOT_DIR/$file"
}

apply_sql "01 base schema" "db/01_schema.sql"
apply_sql "02 senior extensions" "db/04_senior_extensions.sql"
apply_sql "03 base seed" "db/02_seed.sql"
apply_sql "04 senior seed" "db/05_senior_seed.sql"
apply_sql "05 DBNS_884 naming layer" "db/06_dbns884_naming_layer.sql"
apply_sql "06 principal extensions" "db/08_principal_extensions.sql"
apply_sql "07 principal seed" "db/09_principal_seed.sql"
apply_sql "08 public portal + mass seed" "db/12_public_portal_and_mass_seed.sql"
apply_sql "09 validation base" "db/07_validation.sql"
apply_sql "10 validation principal" "db/10_principal_validation.sql"
apply_sql "11 final validation" "db/13_final_validation.sql"

echo "done: database schema, public funnel and demo dataset are ready"
