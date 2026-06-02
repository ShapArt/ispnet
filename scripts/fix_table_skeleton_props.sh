#!/usr/bin/env bash
set -euo pipefail
# Исправляет ошибку Next.js/TypeScript: TableSkeletonRows принимает columns, а не cols.
# Запускать из корня проекта: bash scripts/fix_table_skeleton_props.sh
files=(
  frontend/app/billing/page.tsx
  frontend/app/customers/page.tsx
  frontend/app/tickets/page.tsx
  frontend/app/audit/page.tsx
  frontend/app/reports/page.tsx
  frontend/app/noc/page.tsx
  frontend/app/security/page.tsx
  frontend/app/ops/page.tsx
  frontend/app/provisioning/page.tsx
  frontend/app/governance/page.tsx
  frontend/app/risk/page.tsx
  frontend/app/quality/page.tsx
  frontend/app/sre/page.tsx
)
for file in "${files[@]}"; do
  if [[ -f "$file" ]]; then
    perl -0pi -e 's/(<TableSkeletonRows[^>]*?)\scols=/$1 columns=/g' "$file"
    echo "checked $file"
  fi
done
echo "Done. Now run: docker compose build --no-cache frontend"
