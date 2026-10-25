#!/bin/bash
# One command, whole proof: table, tests, mutants. Exit 0 only if all three pass.
set -uo pipefail
cd "$(dirname "$0")"
PY="${PY:-python3}"
"$PY" evaluate.py || exit 1
echo
"$PY" tests/test_harness.py || exit 1
echo
"$PY" mutants.py
