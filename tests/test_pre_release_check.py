"""scripts/pre-release-check.sh runs every script a CI step runs.

ho-ke67p9v. ci.yml runs check_contract_test_sync.sh only on pull_request, so
a green push run says nothing about it; the pre-release check is the one
local run that can stand in for the release PR's.
"""

import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
CI = ROOT / ".github" / "workflows" / "ci.yml"
PRE_RELEASE = ROOT / "scripts" / "pre-release-check.sh"

_INVOKED = re.compile(r"\b(?:bash|python3?)\s+(scripts/[\w./-]+)")


def _ci_scripts() -> set[str]:
    return set(_INVOKED.findall(CI.read_text()))


def _pre_release_scripts() -> set[str]:
    run_lines = [line for line in PRE_RELEASE.read_text().splitlines()
                 if line.lstrip().startswith("run_check ")]
    return set(_INVOKED.findall("\n".join(run_lines)))


def test_ci_runs_scripts_this_test_can_see() -> None:
    assert "scripts/check_contract_test_sync.sh" in _ci_scripts()


def test_every_script_ci_runs_is_run_by_the_pre_release_check() -> None:
    missing = sorted(_ci_scripts() - _pre_release_scripts())
    assert not missing, (
        "ci.yml runs these and scripts/pre-release-check.sh does not; add a "
        "run_check for each:\n  " + "\n  ".join(missing)
    )
