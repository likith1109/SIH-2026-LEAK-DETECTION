#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec .venv/bin/python -m uvicorn bengaluru_integration.dashboard.backend.main:app --host 127.0.0.1 --port "${PORT:-8765}"
