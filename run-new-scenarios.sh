#!/usr/bin/env bash
# Run the new and changed scenarios on the app from the base branch (default: origin/main).
# Every one must fail, and every new Then function must fail at least once.
# To compare with another branch or commit: ./run-new-scenarios.sh BRANCH
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
if ! .venv/bin/python -c "import pytest, xdist" 2>/dev/null; then
  .venv/bin/python -m pip install --quiet -r acceptance/requirements.txt
fi

.venv/bin/python -m acceptance.new_scenarios "$@"
