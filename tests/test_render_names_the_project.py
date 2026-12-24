"""STATUS.md and SUMMARY.md name the audited project (tqdm run-1 postmortem §F9).

Both headers printed ``**Project:** {{ protocol.name }} v{{ protocol.version }}``,
which is "holtz v1.0.0" on every run whatever it audits. The audited project
is on the ledger: every finding, and every recon step from Step 0, carries
``project=``. The header takes it by the rule ``merge_punchlists._CONTEXT_SQL``
uses for the run's project and run: the latest event that carries both.
"""
from __future__ import annotations

import os
import subprocess
import sys

import pytest

pytestmark = [pytest.mark.slow]

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_DIR = os.path.join(REPO_ROOT, "enforcement")
sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))


def _binary() -> str:
    from _resolve import ensure_sahjhan
    binary = ensure_sahjhan()
    if not binary:
        pytest.skip("sahjhan binary not available")
    return binary


def _sahjhan(binary: str, project_root: str, *args: str) -> None:
    result = subprocess.run(
        [binary, "--config-dir", CONFIG_DIR, *args],
        capture_output=True, text=True, cwd=project_root, timeout=30,
    )
    assert result.returncode == 0, f"sahjhan {' '.join(args)}: {result.stdout}\n{result.stderr}"


def _finding(binary: str, project_root: str, finding_id: str, project: str) -> None:
    _sahjhan(
        binary, project_root, "event", "finding",
        "--field", f"project={project}", "--field", "run=1", "--field", "auditor=holtz",
        "--field", "phase=audit", "--field", "step=6", "--field", f"id={finding_id}",
        "--field", "severity=HIGH", "--field", "category=correctness",
        "--field", "location=src/x.py:10", "--field", "perspective=integration",
        "--field", "predicted_by=none", "--field", "reachability=user_reachable",
        "--field", "description=d",
    )


def _project_line(project_root: str, basename: str) -> str:
    path = os.path.join(project_root, "docs", "holtz", basename)
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("**Project:**"):
                return line.rstrip("\n")
    return f"(no Project line in {basename})"


@pytest.fixture
def run_one(tmp_path):
    """Run 1 active through the marker, past ``run_start``."""
    binary = _binary()
    root = str(tmp_path)
    _sahjhan(binary, root, "init")
    _sahjhan(binary, root, "ledger", "create", "--from", "run", "1", "--activate")
    _sahjhan(binary, root, "transition", "run_start")
    return binary, root


def test_the_project_is_unknown_until_an_event_names_it(run_one):
    """``run_start`` renders STATUS.md before any event carries a project."""
    _binary_path, root = run_one
    assert _project_line(root, "STATUS.md") == "**Project:** ?"


def test_status_names_the_audited_project(run_one):
    binary, root = run_one
    _finding(binary, root, "BH-001", "tqdm")
    assert _project_line(root, "STATUS.md") == "**Project:** tqdm"


def test_summary_names_the_audited_project(run_one):
    """Written here by a bare ``sahjhan render``, which ignores triggers. When a
    run writes it is ``test_summary_render.py``'s subject."""
    binary, root = run_one
    _finding(binary, root, "BH-001", "tqdm")
    _sahjhan(binary, root, "render")
    assert _project_line(root, "SUMMARY.md") == "**Project:** tqdm"


def test_the_latest_event_names_the_project(run_one):
    """The merge's rule: the last event carrying a project and a run."""
    binary, root = run_one
    _finding(binary, root, "BH-001", "first")
    _finding(binary, root, "BH-002", "second")
    assert _project_line(root, "STATUS.md") == "**Project:** second"
