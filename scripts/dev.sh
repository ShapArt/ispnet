#!/usr/bin/env bash
set -euo pipefail

docker compose up -d --build
./scripts/apply_db.sh

echo "\nOpen:"
echo "- UI:  http://localhost:3000"
echo "- API: http://localhost:8000/api/docs"
