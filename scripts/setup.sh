#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-dashboard.txt
.venv/bin/python scripts/download_campus_data.py
mkdir -p bengaluru_integration/evidence
.venv/bin/python bengaluru_integration/tools/audit_iiitb.py
.venv/bin/python bengaluru_integration/tools/evaluate_baseline.py
npm --prefix bengaluru_integration/dashboard/frontend ci --no-audit --no-fund
npm --prefix bengaluru_integration/dashboard/frontend run build
printf '%s\n' 'Ready: bash scripts/start.sh'
