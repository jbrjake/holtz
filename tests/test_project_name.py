"""Every event names the audited project by its folder.

The taught commands spelled out ``project=holtz``, and so did ``session_start``,
so tqdm's STATUS.md read "Project: holtz".
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

from git_env import scrubbed_env

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "enforcement" / "hooks"

pytestmark = pytest.mark.contract


def _taught() -> list[tuple[str, str]]:
    """``(file, value)`` for each ``project=`` a command is taught with."""
    files = [*(REPO_ROOT / "skills").rglob("*.md"), *(REPO_ROOT / "agents").glob("*.md"),
             REPO_ROOT / "enforcement" / "hooks.toml"]
    return [(path.name, value) for path in files
            for value in re.findall(r"--field project=(\S+)", path.read_text(encoding="utf-8"))]


def test_no_taught_command_spells_out_a_project() -> None:
    taught = _taught()
    assert len(taught) > 30
    assert {value for _, value in taught} == {"<project>"}


def test_the_reader_is_told_what_the_placeholder_is() -> None:
    skill = (REPO_ROOT / "skills" / "holtz" / "SKILL.md").read_text(encoding="utf-8")
    told = skill.index("name of the audited project's folder")
    assert told < skill.index("--field project=<project>")
    references = REPO_ROOT / "skills" / "holtz" / "references"
    dispatch = (references / "phase-fix-loop.md").read_text(encoding="utf-8")
    given = dispatch[dispatch.index("Give each: the finding"):].splitlines()[0]
    assert "the project's name" in given, "a fixer's own folder is its worktree's"
    brief = (references / "fixer-brief.md").read_text(encoding="utf-8")
    assert "the project's name (`<project>`)" in brief


def test_it_is_the_same_from_a_subdirectory_and_a_linked_worktree(tmp_path: Path) -> None:
    project = tmp_path / "tqdm"
    (project / "src").mkdir(parents=True)
    git = ["git", "-C", str(project), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    for command in (["init", "-q"], ["commit", "-q", "--allow-empty", "-m", "root"],
                    ["worktree", "add", "-q", str(tmp_path / "agent-1")]):
        subprocess.run([*git, *command], check=True, env=scrubbed_env())
    asked = subprocess.run(
        [sys.executable, "-c",
         "import sys; from _common import project_name; print(*map(project_name, sys.argv[1:]))",
         str(project), str(project / "src"), str(tmp_path / "agent-1")],
        cwd=HOOKS_DIR, capture_output=True, text=True, timeout=30, check=True)
    assert asked.stdout.split() == ["tqdm"] * 3


def test_every_hook_takes_the_name_from_there_or_from_the_ledger() -> None:
    spelled = {
        (path.name, value.strip())
        for path in HOOKS_DIR.glob("*.py")
        for value in re.findall(r"\"project\": (.+?),\n", path.read_text(encoding="utf-8"))
    }
    assert len(spelled) >= 9, spelled
    own = {(name, value) for name, value in spelled
           if value != "project_name(cwd)" and ".get(\"project\"" not in value}
    assert own == set()
