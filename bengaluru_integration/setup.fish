#!/usr/bin/env fish
set -l repo_root (path dirname (path dirname (status filename)))
cd $repo_root; or exit 1
bash scripts/setup.sh; or exit 1
# Existing fish launch commands expect this location.
if not test -e bengaluru_integration/.venv
    ln -s ../.venv bengaluru_integration/.venv
end
echo 'Ready. Run: bash scripts/start.sh'
