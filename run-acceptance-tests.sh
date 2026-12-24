#!/usr/bin/env bash
# Check each spec.md, generate pytest files, and run them.
# Extra arguments go to pytest, for example: ./run-acceptance-tests.sh -k worker
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
if ! .venv/bin/python -c "import pytest" 2>/dev/null; then
  .venv/bin/python -m pip install --quiet -r acceptance/requirements.txt
fi

shopt -s nullglob
specs=(features/*/spec.md)
if [ ${#specs[@]} -eq 0 ]; then
  echo "No spec.md files found in features/" >&2
  exit 1
fi
.venv/bin/python -m acceptance.check "${specs[@]}"

tests=()
for spec in "${specs[@]}"; do
  dir=$(dirname "$spec")
  name=$(basename "$dir" | tr '-' '_')
  rm -rf "$dir/.build/generated"
  mkdir -p "$dir/.build/generated"
  .venv/bin/python acceptance/dae_gherkin.py "$spec" "$dir/.build/spec.json"
  .venv/bin/python -m acceptance.generator "$dir/.build/spec.json" "$spec" "$dir/.build/generated/test_$name.py"
  tests+=("$dir/.build/generated/test_$name.py")
done

.venv/bin/python -m pytest "${tests[@]}" "$@"
