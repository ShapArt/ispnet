#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-ispnet-ultra.zip}"

cd "$ROOT_DIR"

# remove heavy dirs if exist
rm -rf frontend/node_modules frontend/.next backend/.pytest_cache backend/__pycache__ || true

zip -r "$OUT" . -x "*.git/*" "*.DS_Store" "__pycache__/*" "node_modules/*"

echo "Created: $ROOT_DIR/$OUT"
