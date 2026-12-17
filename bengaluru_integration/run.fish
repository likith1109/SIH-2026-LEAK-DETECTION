#!/usr/bin/env fish
# Foreground launcher; Ctrl+C stops only the selected local service.
set -l repo_root (path dirname (path dirname (status filename)))
cd $repo_root; or exit 1
set -l py $repo_root/bengaluru_integration/.venv/bin/python
if not test -x $py
    echo 'Environment missing. Run: fish bengaluru_integration/setup.fish'
    exit 1
end
set -l mode integrated
if test (count $argv) -gt 0
    set mode $argv[1]
end
switch $mode
    case integrated
        echo 'Open http://127.0.0.1:8765 — integrated recorded-data dashboard'
        env PYTHONDONTWRITEBYTECODE=1 $py -m uvicorn bengaluru_integration.dashboard.backend.main:app --host 127.0.0.1 --port 8765
    case fallback
        echo 'Open http://127.0.0.1:8766 — preserved original synthetic dashboard'
        env PYTHONDONTWRITEBYTECODE=1 $py -m uvicorn bengaluru_integration.fallback_server:app --host 127.0.0.1 --port 8766
    case iiitb
        echo 'Open http://127.0.0.1:8503 — IIITB offline dashboard'
        env PYTHONDONTWRITEBYTECODE=1 $py -m streamlit run bengaluru_integration/third_party/iiitb/offline_dashboard.py --server.headless true --server.address 127.0.0.1 --server.port 8503 --browser.gatherUsageStats false
    case '*'
        echo 'Usage: fish bengaluru_integration/run.fish [integrated|fallback|iiitb]'
        exit 2
end
