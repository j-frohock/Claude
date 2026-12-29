#!/usr/bin/env bash
# Start the overnight loop. All logic is in omega.py.
exec python3 "$(dirname "$0")/omega.py" run "$@"
