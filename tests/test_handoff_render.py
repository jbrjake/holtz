"""HANDOFF.md: what one context leaves the next, rendered from the ledger.

RULED (Jon, 2026-12-24): rendered, not written by the agent. In tqdm run 2 the agent
wrote its own, and each `/clear` came to cost a reread of about 100,000 characters.
So what these tests hold is as much what it leaves out as what it says.
"""
from __future__ import annotations

import os
import re
import shlex

import pytest

from hook_runner import run_hook
from seeded_plugin import seed
from test_stale_sweep import _Board

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REFERENCES = os.path.join(REPO_ROOT, "skills", "holtz", "references")


@pytest.fixture
def board(tmp_path, tmp_path_factory):
    return _Board(str(tmp_path), tmp_path_factory.mktemp("plugin"))


def _handoff(board) -> str:
    with open(os.path.join(board.root, "docs", "holtz", "HANDOFF.md"), encoding="utf-8") as fh:
        return fh.read()


def _line(board, label: str) -> str:
    found = re.findall(rf"^(?:- |\*\*){label}:(?:\*\*)? (.*)$", _handoff(board), re.M)
    assert len(found) == 1, _handoff(board)
    return found[0]


def _clear(board) -> None:
    board.sah(*seed("awaiting_clear"))


def _decide(board, text: str, check: bool = True):
    return board.sah("event", "decision", "--field", "project=t", "--field", "run=1",
                     "--field", "auditor=holtz", "--field", f"text={text}", check=check)


def test_it_hands_over_the_window_that_ended_before_and_after_resume(board):
    board.sah(*seed("fix_loop"))
    board.file("BH-001")
    board.file("BH-002")
    board.resolve("BH-001")
    _clear(board)
    assert (_line(board, "Closed"), _line(board, "Filed")) == ("BH-001", "BH-001, BH-002")

    board.sah(*seed("fix_loop"))
    board.file("BH-003")
    board.sah(*seed("fix_loop"))  # any transition renders it
    assert _line(board, "Filed") == "BH-001, BH-002", "the window being worked is not over"

    _clear(board)
    assert (_line(board, "Closed"), _line(board, "Filed")) == ("none", "BH-003")


def test_it_names_what_is_urgent_and_counts_the_rest(board):
    board.sah(*seed("fix_loop"))
    for finding, severity in (("BH-001", "CRITICAL"), ("BH-002", "HIGH"), ("BH-003", "MEDIUM"),
                              ("BJ-004", "LOW"), ("BH-005", "HIGH"), ("BH-006", "HIGH")):
        board.file(finding, severity=severity)
    board.resolve("BH-005")
    board.defer_cant_reproduce("BH-006")
    for finding in ("BH-002", "BH-005"):
        board.sah("event", "fix_start", "--field", f"finding_id={finding}",
                  "--field", "project=t", "--field", "run=1", "--field", "auditor=holtz")
    _clear(board)
    text = _handoff(board)
    assert "2 CRITICAL or HIGH, 1 MEDIUM, 1 LOW." in text
    assert re.findall(r"^- (B[HJ]-\d{3}) (\w+)", text, re.M) == [
        ("BH-001", "CRITICAL"), ("BH-002", "HIGH")]
    assert _line(board, "Started and not closed") == "BH-002"
    assert _line(board, "Last ids used") == "BH-006, BJ-004"


def test_it_does_not_grow_with_the_run(board):
    board.sah(*seed("fix_loop"))
    for n in range(1, 41):
        board.file(f"BH-{n:03d}")
    for n in range(20):
        _decide(board, f"decision {n:02d} " + "x" * 280)
    _clear(board)
    text = _handoff(board)
    assert "40 CRITICAL or HIGH" in text
    assert len(re.findall(r"^- BH-\d{3} HIGH", text, re.M)) == 10
    told = re.findall(r"^- decision (\d\d)", text, re.M)
    assert told == [f"{n:02d}" for n in range(19, 4, -1)], "the last fifteen, newest first"
    assert len(text) < 7000


def test_a_decision_shows_at_once_and_is_one_short_line(board):
    board.sah(*seed("fix_loop"))
    _decide(board, "BH-710: stop putting stand-ins into logger.handlers")
    assert "- BH-710: stop putting stand-ins into logger.handlers" in _handoff(board)
    for text in ("x" * 301, "two\nlines", " starts blank"):
        assert _decide(board, text, check=False).returncode != 0, text[:12]


def test_the_taught_command_records_one(board):
    board.sah(*seed("fix_loop"))
    with open(os.path.join(REFERENCES, "window-handoff.md"), encoding="utf-8") as fh:
        taught = re.search(r"^sahjhan .* event decision .*$", fh.read(), re.M)
    assert taught
    command = taught.group(0).replace("run=N", "run=1").replace("<decision>", "keep the lock")
    words = shlex.split(command)
    board.sah(*words[words.index("event"):])
    assert "- keep the lock" in _handoff(board)


def test_it_is_read_after_the_clear_and_before_resume():
    with open(os.path.join(REFERENCES, "phase-fix-loop.md"), encoding="utf-8") as fh:
        text = fh.read()
    step = text[text.index("3. After `/clear`"):]
    assert step.index("docs/holtz/HANDOFF.md") < step.index("transition resume")


@pytest.mark.hook_e2e
def test_an_agent_may_not_write_it(tmp_path):
    for event in (
        {"tool_name": "Write", "tool_input": {"file_path": "docs/holtz/HANDOFF.md", "content": "x"}},
        {"tool_name": "Bash", "tool_input": {"command": "echo x > docs/holtz/HANDOFF.md"}},
    ):
        out = run_hook("enforcement/hooks/_sahjhan_bootstrap.py", {**event, "cwd": str(tmp_path)})
        assert out["hookSpecificOutput"]["permissionDecision"] == "deny", event
