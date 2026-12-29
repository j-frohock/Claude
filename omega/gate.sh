#!/usr/bin/env bash
# The definition of green. Exit 0 = every check passed, 1 = a check failed, 2 = no checks found.
# Add project-specific checks (lint, type-check, build) in omega/gate.local.sh.
cd "$(dirname "$0")/.." || exit 1
ran=0; failed=0
check() { ran=1; echo "== $*"; "$@" || { echo "FAILED: $*"; failed=1; }; }

if [ -f package.json ] && python3 -c 'import json,sys
s=json.load(open("package.json")).get("scripts",{}).get("test","")
sys.exit(0 if s and "no test specified" not in s else 1)'; then check npm test --silent; fi
if compgen -G 'tests/test_*.py' >/dev/null || compgen -G 'test_*.py' >/dev/null; then
  if python3 -c 'import pytest' 2>/dev/null; then check python3 -m pytest -q
  elif [ -d tests ]; then check python3 -m unittest discover -s tests
  else check python3 -m unittest discover; fi
fi
[ -f go.mod ] && check go test ./...
[ -f Cargo.toml ] && check cargo test --quiet
[ -f omega/gate.local.sh ] && check bash omega/gate.local.sh

[ "$ran" = 0 ] && { echo "No checks found: add tests or omega/gate.local.sh"; exit 2; }
[ "$failed" = 0 ] && echo "GATE GREEN" || { echo "GATE RED"; exit 1; }
