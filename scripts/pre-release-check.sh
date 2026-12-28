#!/usr/bin/env bash
# scripts/pre-release-check.sh
#
# Run ALL pre-release checks in one command.
# Exit 0 = ready to release. Exit 1 = not ready.
#
# This replaces the multi-step manual checklist. One command,
# impossible to skip steps.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

# Activate the project venv so python3/pytest/ruff/mypy resolve to the
# installed dependencies. Mirrors git-hooks/pre-commit. Without this, a
# machine whose bare interpreter lacks pytest fails these gates spuriously
# ("No module named pytest") even though the suite is green in the venv.
if [[ -f .venv/bin/activate ]]; then
    # shellcheck disable=SC1091
    source .venv/bin/activate
fi

FAILURES=0

run_check() {
    local name="$1"
    shift
    echo ""
    echo "=== $name ==="
    if "$@"; then
        echo "--- $name: PASS ---"
    else
        echo "--- $name: FAIL ---"
        FAILURES=$((FAILURES + 1))
    fi
}

# --- Static analysis ---
run_check "Ruff" ruff check .
run_check "Mypy" mypy --explicit-package-bases skills/holtz/scripts/ hooks/ enforcement/hooks/ scripts/ enforcement/scripts/

# --- Enforcement layering: is every gate satisfiable, and does it mean what
#     it says? (#82) Config in, findings out — no ledger, no gate execution. ---
run_check "Enforcement Lint" bash scripts/lint-enforcement.sh

# --- Contract and schema gates ---
run_check "Contract Gate" python3 scripts/contract_gate.py
# CI runs this only on pull_request: skill edits since main need contract-test
# changes or [skip-contract] in one of HEAD's 50 newest commit messages.
run_check "Contract Test Sync" bash scripts/check_contract_test_sync.sh
run_check "Schema Freshness" python3 -m pytest tests/test_hook_schema_freshness.py -v

# --- Sahjhan pin single-source-of-truth (prevents marker/pin drift) ---
run_check "Sahjhan Pin Consistency" python3 scripts/check_sahjhan_pin.py

# --- Full test suite with coverage ---
run_check "Full Test Suite" python3 -m pytest \
    --cov=skills/holtz/scripts --cov=hooks --cov=enforcement/hooks \
    --cov-report=term-missing --cov-fail-under=80

# --- Live hook validation ---
run_check "Hook Smoke Test" scripts/smoke-test-hooks.sh --verbose

# --- Version bump check ---
run_check "Version Bump" bash -c '
    CURRENT=$(python3 -c "import json; print(json.load(open(\".claude-plugin/plugin.json\"))[\"version\"])")
    LATEST_TAG=$(git describe --tags --abbrev=0 2>/dev/null || echo "v0.0.0")
    LATEST_VER=${LATEST_TAG#v}
    if [ "$CURRENT" = "$LATEST_VER" ]; then
        echo "FAIL: Version $CURRENT matches latest tag. No version bump detected."
        exit 1
    fi
    echo "Version: $CURRENT (latest tag: $LATEST_TAG)"
'

# --- Summary ---
echo ""
echo "========================================"
if [ "$FAILURES" -gt 0 ]; then
    echo "PRE-RELEASE CHECK: $FAILURES FAILURE(S)"
    echo "Fix failures before releasing."
    exit 1
fi
echo "PRE-RELEASE CHECK: ALL PASSED"
echo "Ready to release."
