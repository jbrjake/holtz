"""Archiving a run the way SKILL.md teaches leaves the next run able to converge.

The engine tracks the documents it renders and the ledgers it appends to. Take
one away and `bash_guard.py` records a permanent `protocol_violation`, on
whichever run is active when it looks, and `converge` refuses a run that has
one. So the resume list copies the rendered documents and leaves the ledgers
alone (ho-7tajz6p).

The commands here are built from the skill's own text, so the text is what is
tested.
"""
from __future__ import annotations

import os
import re
import shutil
import sys
import tomllib
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tests"))

from hook_runner import run_hook  # noqa: E402
from test_amplification_breaker import _Run  # noqa: E402


def _archive_item() -> str:
    """The resume list's item on starting fresh."""
    text = (REPO_ROOT / "skills" / "holtz" / "SKILL.md").read_text(encoding="utf-8")
    resume = text.split("Before starting ANY work", 1)[1].split("## Invocation Modes", 1)[0]
    return next(ln for ln in resume.splitlines() if ln.startswith("4. "))


def _named_after(verb: str) -> set[str]:
    """The files the item names in the sentence that starts with ``verb``."""
    sentence = re.search(rf"\b{verb} [^.]*?((?:`[^`]+`[^`]*?)+)\. ", _archive_item())
    return set(re.findall(r"`([^`]+)`", sentence.group(1))) if sentence else set()


def _rendered() -> set[str]:
    with open(REPO_ROOT / "enforcement" / "renders.toml", "rb") as fh:
        return {render["target"] for render in tomllib.load(fh)["renders"]}


@pytest.mark.contract
def test_the_skill_copies_every_document_the_engine_renders():
    assert _named_after("Copy") == _rendered()


@pytest.mark.contract
def test_the_skill_moves_nothing_the_engine_tracks():
    moved = _named_after("Move")
    assert moved, "the item no longer says what to move"
    assert not moved & _rendered(), moved
    assert "runs/" not in moved, moved
    assert "runs/" in _named_after("Leave")


@pytest.mark.slow
@pytest.mark.hook_e2e
class TestTheNextRunAfterAnArchive:
    @staticmethod
    def _violations_on_run_2(daemon: dict, archive) -> int:
        """Audit, archive with ``archive(docs, target)``, start run 2, look."""
        first = _Run(daemon)
        first.file("BH-001")
        root = Path(daemon["project_root"])

        def after_bash(hook: str, command: str, stdout: str = "") -> None:
            run_hook(
                os.path.join(daemon["hooks_dir"], hook),
                {"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": str(root),
                 "session_id": "s", "tool_input": {"command": command},
                 "tool_response": {"stdout": stdout, "stderr": ""}},
                cwd=str(root),
                env={**os.environ, "CLAUDE_PLUGIN_ROOT": daemon["plugin_root"]},
            )

        # The skill's first command, which is what makes enforcement fresh.
        status = f'sahjhan --config-dir "{daemon["config_dir"]}" status'
        after_bash("protocol_tracker.py", status, first.sah("status").stdout)

        docs = root / "docs" / "holtz"
        target = docs / "archive" / "2026-01-01-run01"
        target.mkdir(parents=True)
        archive(docs, target)
        assert (target / "PUNCHLIST.md").is_file(), "nothing was archived"

        first.sah("ledger", "create", "--from", "run", "2", "--activate")
        first.sah("transition", "run_start")
        after_bash("bash_guard.py", "ls docs/holtz")
        ledger = docs / "runs" / "2" / "ledger.jsonl"
        return ledger.read_text(encoding="utf-8").count('"protocol_violation"')

    def test_the_taught_archive_leaves_the_next_run_clean(self, seeded_daemon):
        def as_taught(docs: Path, target: Path) -> None:
            for name in _named_after("Copy"):
                if (docs / name).is_file():
                    shutil.copy2(docs / name, target)

        assert self._violations_on_run_2(seeded_daemon, as_taught) == 0

    def test_moving_them_marks_the_next_run(self, seeded_daemon):
        """The control: this is what the copy is for."""
        def by_moving(docs: Path, target: Path) -> None:
            for path in docs.glob("*.md"):
                shutil.move(path, target)

        assert self._violations_on_run_2(seeded_daemon, by_moving) > 0
