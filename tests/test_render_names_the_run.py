"""Every run-scoped render names the run it shows (tqdm run-1 postmortem §F9).

The skill opens a run with ``ledger create --from run N --activate`` and never
passes ``--ledger`` after that, so every later command reaches run N through
the active-ledger marker. The five run-scoped templates print
``**Run:** {{ template_instance_id | default(value="?") }}``. Through sahjhan
0.28.3 a render got ``template_instance_id`` only from ``--ledger``, so a whole
run printed ``**Run:** ?``. sahjhan 0.29.0 names the ledger the command
resolved, marker included (holtz#ho-whmfx2g).

Run 2 is opened after run 1, so the number can only have come from the marker:
a render that fell back to the default prints ``?``, and one that took the
template's first instance prints ``1``.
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

RUN_LINE = "**Run:** 2"

_COMMON = [
    "--field", "project=t", "--field", "run=2", "--field", "auditor=holtz",
    "--field", "phase=audit", "--field", "step=6",
]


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


def _run_line(project_root: str, basename: str) -> str:
    path = os.path.join(project_root, "docs", "holtz", basename)
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("**Run:**"):
                return line.rstrip("\n")
    return f"(no Run line in {basename})"


@pytest.fixture
def run_two(tmp_path):
    """Run 2 active through the marker, past ``run_start``; nothing passes ``--ledger``."""
    binary = _binary()
    root = str(tmp_path)
    _sahjhan(binary, root, "init")
    _sahjhan(binary, root, "ledger", "create", "--from", "run", "1", "--activate")
    _sahjhan(binary, root, "ledger", "create", "--from", "run", "2", "--activate")
    _sahjhan(binary, root, "transition", "run_start")
    return binary, root


def test_a_transition_render_names_the_run(run_two):
    """STATUS.md's ``on_transition`` entry, rendered by ``run_start``."""
    _binary_path, root = run_two
    assert _run_line(root, "STATUS.md") == RUN_LINE


def test_a_finding_render_names_the_run(run_two):
    """The finding family's ``on_event`` entries: STATUS, PUNCHLIST, and the archive."""
    binary, root = run_two
    _sahjhan(
        binary, root, "event", "finding", "--field", "id=BH-001",
        "--field", "severity=HIGH", "--field", "category=correctness",
        "--field", "location=src/x.py:10", "--field", "perspective=integration",
        "--field", "predicted_by=none", "--field", "reachability=user_reachable",
        "--field", "description=d", *_COMMON,
    )
    lines = {name: _run_line(root, name) for name in ("STATUS.md", "PUNCHLIST.md", "PUNCHLIST-ARCHIVE.md")}
    assert lines == dict.fromkeys(lines, RUN_LINE)


def test_a_deferral_render_names_the_run(run_two):
    """DEFERRED.md renders on ``finding_deferred``, not on ``finding``."""
    binary, root = run_two
    _sahjhan(
        binary, root, "event", "finding", "--field", "id=BH-001",
        "--field", "severity=LOW", "--field", "category=correctness",
        "--field", "location=src/x.py:10", "--field", "perspective=integration",
        "--field", "predicted_by=none", "--field", "reachability=theoretical",
        "--field", "description=d", *_COMMON,
    )
    _sahjhan(binary, root, "event", "finding_deferred", "--field", "id=BH-001",
             "--field", "reason=low_priority", *_COMMON)
    assert _run_line(root, "DEFERRED.md") == RUN_LINE


def test_sahjhan_render_names_the_run(run_two):
    """A bare ``sahjhan render`` rewrites STATUS.md with the run named."""
    binary, root = run_two
    os.remove(os.path.join(root, "docs", "holtz", "STATUS.md"))
    _sahjhan(binary, root, "render")
    assert _run_line(root, "STATUS.md") == RUN_LINE
