# Teammate checkout verification — 17 December 2026

Publication target: the existing public `likith1109/SIH-2026-LEAK-DETECTION` repository, on the new `jalrakshak` branch. The existing `master` branch and its newer history are preserved. No force push or history rewrite is used.

Verification ran from `/tmp/jalrakshak-clean-checkout`, populated from the staged Git tree using a separate shared/no-checkout clone, `read-tree` and `checkout-index`. No application dependencies, frontend modules, campus files or derived recorded tables were copied from the working application. A new Python 3.11 virtual environment was installed from the documented manifest; campus inputs were fetched directly from their pinned publisher and checksum-verified; recorded tables/baseline and the production frontend were rebuilt with the README commands. A stalled HTTP-client download exposed during verification was replaced with curl connection limits, retries and checksum checks. The original app remained on port 8765; the independent checkout ran on port 8771 using `PORT=8771 bash scripts/start.sh`.

Results:

- `bash scripts/setup.sh`: passed, including fresh Python installation, source downloads, local preparation and `npm ci`/Vite build.
- `.venv/bin/python -m pytest bengaluru_integration/tests -q`: **15 passed**.
- `(cd simulation_v2 && ../.venv/bin/python -m pytest -q)`: **5 passed**.
- `JALRAKSHAK_URL=http://127.0.0.1:8771 .venv/bin/python scripts/verify_checkout.py`: **164 artifact hashes passed**; recorded alert traces, all held-out scenarios for both methods, controlled examples and preserved synthetic APIs passed.
- Fresh recorded baseline evaluation matched the original working application's evaluation exactly, including eight held-out flags. GNN weights/predictions were not retrained or replaced.
- Chrome checks on the clean server passed navigation, recorded play/pause/reset, anomaly highlighting, source tracing, consumption graph, persistence review, baseline/GNN scenario switching, candidate/truth overlays, simulation playback/reset, generated controls and preserved synthetic demo graphs/alerts/playback. No page errors or failed HTTP responses; 390px recorded layout passed. The optional browser driver used the already-installed Playwright/Chrome, while the application itself ran entirely in the new checkout/environment. Browser test output-directory creation was also fixed for fresh checkouts.

Before commit, the staged files were inspected for private-key material, GitHub/cloud/API token patterns and literal secret assignments, and for excluded paths. No secret findings or prohibited files were found. Upstream campus inputs, derived recorded tables, row-level evidence, campus screenshots, restore archives, environments, modules and caches are excluded. Tracked historical simulation caches/transient files are removed from the new branch while their local files are preserved.

Included checkpoints are only 10,169 and 9,181 bytes (plus the identical legacy fallback checkpoint); no Git LFS or external model hosting is needed. Larger future checkpoints should use a separately versioned artifact store or LFS rather than ordinary Git blobs. Current synthetic inputs/results and their checksums are included.

Campus materials remain available only through the publisher download procedure and are Git-ignored. Redistribution permission remains unconfirmed; this publication makes no grant of upstream rights. Historical local handoffs may refer to excluded audit archives; the root README is the current teammate setup guide.
