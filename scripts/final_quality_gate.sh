#!/usr/bin/env bash

set -u

cd "$(dirname "$0")/.."

FAILED=0
WARNINGS=0

run_check() {
    local name="$1"
    shift

    echo
    echo "=================================================="
    echo "CHECK: $name"
    echo "=================================================="

    if "$@"; then
        echo "[PASS] $name"
    else
        echo "[FAIL] $name"
        FAILED=$((FAILED + 1))
    fi
}

echo "FORTRESS DATA - FINAL QUALITY GATE"
echo "Full project validation"

run_check "Python compilation" \
    python -m compileall -q src scripts tests

run_check "Complete test suite" \
    python -m pytest -q

if command -v ruff >/dev/null 2>&1; then
    run_check "Ruff static analysis" \
        ruff check src scripts tests
else
    echo "[WARN] Ruff is not installed."
    WARNINGS=$((WARNINGS + 1))
fi

run_check "Git whitespace validation" \
    git diff --check

run_check "Source version catalog" \
    python scripts/compare_psc_eb_versions.py --list

echo
echo "=================================================="
echo "FINAL QUALITY GATE SUMMARY"
echo "=================================================="
echo "Failures: $FAILED"
echo "Warnings: $WARNINGS"

if [ "$FAILED" -gt 0 ]; then
    echo "RESULT: FAILED - corrections required."
    exit 1
fi

echo "RESULT: PASSED"
echo "No Silver ingestion was executed."
