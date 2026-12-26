"""A finding about a test is shown failing on a mutant, and the record says so.

A new test for code that is right passes, so "write a failing test" cannot be
followed. tqdm run 2 closed 65 such findings by breaking a copy of the code, and
recorded each as if the test had failed on the code as it stood.
"""
from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
REFERENCES = REPO_ROOT / "skills" / "holtz" / "references"
CONFIG_DIR = REPO_ROOT / "enforcement"
sys.path.insert(0, str(CONFIG_DIR / "hooks"))
sys.path.insert(0, str(REPO_ROOT / "tests"))

from hook_runner import run_hook  # noqa: E402

pytestmark = pytest.mark.contract


def _section() -> str:
    text = (REFERENCES / "step-10-fix-loop.md").read_text(encoding="utf-8")
    fast_path = text.split("\n## Fast Path\n", 1)[1].split("\n## ", 1)[0]
    return fast_path.split("\n### Test-only findings\n", 1)[1]


def _command(starts: str) -> str:
    found = re.findall(rf"^\s*({re.escape(starts)}.*)$", _section(), re.M)
    assert len(found) == 1, found
    return found[0]


def test_the_break_is_made_in_a_copy_and_recorded_after_it_fails() -> None:
    section = _section()
    steps = [section.index(part) for part in (
        "and run it", "cp -R", "It must fail", "event test_failed_before_fix")]
    assert steps == sorted(steps)
    assert "break the copy" in section


def test_a_fixer_is_sent_there_before_it_is_told_to_record() -> None:
    brief = (REFERENCES / "fixer-brief.md").read_text(encoding="utf-8")
    sent = brief.index("(step-10-fix-loop.md#test-only-findings)")
    assert brief.index("\n2. Write a failing test") < sent < brief.index("\n3. `sahjhan")


@pytest.mark.hook_e2e
def test_the_copy_holds_the_new_test_and_no_way_back_to_the_worktree(tmp_path) -> None:
    """A copied `.git` would let a git call in the copy change the worktree."""
    project = tmp_path / "project"
    (project / "docs" / "holtz" / ".sahjhan").mkdir(parents=True)
    (project / ".git").write_text("gitdir: /elsewhere\n", encoding="utf-8")
    (project / "test_new.py").write_text("assert True\n", encoding="utf-8")
    command = _command("M=$(mktemp -d)")
    verdict = run_hook("enforcement/hooks/_sahjhan_bootstrap.py", {
        "tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(project)})
    assert "BLOCKED" not in json.dumps(verdict)
    made = subprocess.run(["bash", "-c", command], cwd=project, capture_output=True,
                          text=True, timeout=30, check=True).stdout.strip()
    copy = Path(made)
    assert (copy / "test_new.py").exists() and not (copy / ".git").exists()
    assert (project / ".git").exists()


@pytest.mark.integration
@pytest.mark.parametrize(("mutant", "taken"), [
    ("std.py:88 return True removed", True), ("", False), (" ", False),
])
def test_the_taught_record_names_what_was_broken(tmp_path, mutant: str, taken: bool) -> None:
    from _resolve import ensure_sahjhan  # noqa: PLC0415

    binary = ensure_sahjhan()
    if not binary:
        pytest.skip("sahjhan binary not available")

    def sah(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([binary, "--config-dir", str(CONFIG_DIR), *args],
                              cwd=tmp_path, capture_output=True, text=True, timeout=30)

    assert sah("init").returncode == 0
    words = shlex.split(_command("sahjhan").replace("run=N", "run=1").replace("BH-NNN", "BH-001")
                        .replace("<file>:<line> <what was changed>", mutant))
    recorded = sah(*words[words.index("event"):])
    assert (recorded.returncode == 0) is taken, recorded.stderr
    rows = json.loads(sah("query", "SELECT mutant FROM events WHERE type='test_failed_before_fix'",
                          "--format", "json").stdout or "[]") if taken else []
    assert [row["mutant"] for row in rows] == ([mutant] if taken else [])
