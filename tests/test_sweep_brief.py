"""The sweep brief in phase-fix-loop.md, followed to the letter (ho-svy8gkj).

A sweep agent learns what `lens_quiz.py` wants from its brief or by being
blocked. Everything here that the brief states is read out of the brief: the
report's path, its first line, the answer line and the number of Reads. The hook
runs as a subprocess against a real daemon.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hook_runner import run_hook  # noqa: E402
from seeded_plugin import seed  # noqa: E402

pytestmark = [pytest.mark.slow, pytest.mark.hook_e2e]

DOC = Path(__file__).resolve().parent.parent / "skills/holtz/references/phase-fix-loop.md"
LENS = "security"
NUMBERS = {"three": 3, "four": 4, "five": 5, "six": 6}


def _brief() -> str:
    block = re.search(r"^\*\*Sweep brief\.\*\*.*?^```\n(.*?)^```", DOC.read_text("utf-8"), re.M | re.S)
    assert block, f"{DOC.name} no longer teaches a sweep brief"
    return block.group(1).replace("<lens>", LENS)


def _one(pattern: str) -> str:
    found = set(re.findall(pattern, _brief(), re.M))
    assert len(found) == 1, f"the brief should say one thing: {pattern} -> {found}"
    return found.pop()


class Audit:
    """One lens's quiz bank, staged and checked, in a run sitting in `fix_loop`."""

    def __init__(self, daemon: dict) -> None:
        self.daemon = daemon
        self.root = Path(daemon["project_root"])
        self.artifact = self.root / _one(r"(docs/holtz/audit/\S+\.md)")
        self.reads = NUMBERS[_one(r"Read tool, (\w+) times")]
        self.header = _one(rf"^(LENS: {LENS})$")
        self.answer_line = _one(r"^(LENS: \S+ ANSWERS: )")

        (self.root / "src").mkdir()
        (self.root / "src/thing.py").write_text("def save(path):\n    os.replace(tmp, path)\n")
        self.sah("transition", "run_start")
        self.hook("quiz_capture.py", tool_name="Bash", tool_response={"stdout": "\n".join(
            "QUIZ-QUESTION: " + json.dumps({
                "lens": LENS, "q": f"What does case {n} do?", "a": "B", "opts": ["w", "x", "y", "z"],
                "source": "src/thing.py::save", "evidence": ["os.replace(tmp, path)"],
                "keywords": ["save", "atomic", "thing"],
            }) for n in range(5))})
        reader = {"agent_type": "holtz:quiz-blind-reader"}
        posed = self.hook("quiz_blind_check.py", last_assistant_message="Ready.", **reader)
        token = re.search(r"ANSWERS (\w+)", posed).group(1)
        self.hook("quiz_blind_check.py",
                  last_assistant_message=f"ANSWERS {token}: 1A 2A 3A 4A 5A", **reader)
        self.sah(*seed("fix_loop"))

    def sah(self, *args: str) -> str:
        out = subprocess.run(
            [self.daemon["binary"], "--config-dir", self.daemon["config_dir"], *args],
            cwd=self.root, capture_output=True, text=True)
        assert out.returncode == 0, out.stdout + out.stderr
        return out.stdout

    def hook(self, name: str, **event) -> str:
        """The reason the hook blocks with, or "" when it lets the agent go."""
        out = run_hook(
            os.path.join(self.daemon["hooks_dir"], name), {"cwd": str(self.root), **event},
            cwd=str(self.root), timeout=30,
            env={**os.environ, "CLAUDE_PLUGIN_ROOT": self.daemon["plugin_root"]})
        assert out["_returncode"] == 0, out
        return out.get("reason", "")

    def count(self, event_type: str) -> int:
        return int(json.loads(self.sah(
            "query", f"SELECT count(*) AS n FROM events WHERE type='{event_type}'",
            "--format", "json"))[0]["n"])


class Sweep:
    """A sweep agent that has read its brief."""

    def __init__(self, audit: Audit, tools=None, says=("Reading.",)) -> None:
        self.audit = audit
        audit.artifact.parent.mkdir(parents=True, exist_ok=True)
        audit.artifact.write_text("save() replaces the file atomically. Nothing found in it.\n")
        tools = tools or [("Read", {"file_path": "src/thing.py"})] * audit.reads
        blocks = [{"type": "tool_use", "name": n, "input": i} for n, i in tools]
        blocks += [{"type": "text", "text": t} for t in says]
        self.transcript = audit.root / "agent.jsonl"
        self.transcript.write_text("".join(
            json.dumps({"type": "assistant", "message": {"content": [b]}}) + "\n" for b in blocks))

    def _stop(self, message: str) -> str:
        return self.audit.hook("lens_quiz.py", hook_event_name="SubagentStop",
                               last_assistant_message=message,
                               agent_transcript_path=str(self.transcript))

    def report(self) -> str:
        return self._stop(f"{self.audit.header}\nChecked save(): it is atomic. Nothing found.")

    def answer(self, letters: str) -> str:
        return self._stop(self.audit.answer_line + ",".join(letters) + "\nChecked save().")


@pytest.fixture
def audit(seeded_daemon):
    return Audit(seeded_daemon)


def test_every_sweep_that_follows_the_brief_is_asked_and_passes(audit):
    """A lens needs two sweeps, and each has an agent that has seen no question."""
    for sweep in (1, 2):
        agent = Sweep(audit)
        assert "What does case 0 do?" in agent.report(), f"sweep {sweep}"
        assert agent.answer("BBBBB") == "", f"sweep {sweep}"
        assert (audit.count("quiz_posed"), audit.count("quiz_answered")) == (sweep, sweep)
    assert audit.count("quiz_failed") == 0


def test_an_answer_the_hook_cannot_read_gets_the_questions_again(audit):
    agent = Sweep(audit)
    posed = agent.report()
    assert agent._stop(f"{audit.header}\nMy answers for save() are B, B, B, B and B.") == posed


def test_a_pass_clears_the_attempts_before_it(audit):
    """Otherwise a miss or two in each sweep adds up to an exhausted lens, which
    only the user can clear."""
    for _ in range(2):
        agent = Sweep(audit)
        agent.report()
        for attempt in (1, 2):
            assert f"attempt {attempt}/3" in agent.answer("AAAAA")
        assert agent.answer("BBBBB") == ""
    assert (audit.count("quiz_failed"), audit.count("quiz_exhausted")) == (4, 0)


def test_three_misses_in_one_sweep_still_exhaust_the_lens(audit):
    agent = Sweep(audit)
    agent.report()
    assert [bool(agent.answer("AAAAA")) for _ in range(3)] == [True, True, False]
    assert (audit.count("quiz_answered"), audit.count("quiz_exhausted")) == (0, 1)


def test_the_same_pass_seen_twice_is_recorded_once(audit):
    agent = Sweep(audit)
    agent.report()
    assert agent.answer("BBBBB") == agent.answer("BBBBB") == ""
    assert audit.count("quiz_answered") == 1


def test_a_report_made_only_through_the_hand_back_tool_counts(audit):
    """In auto mode the report is the tool's input, so the transcript holds no
    text naming what was checked. `last_assistant_message` has it."""
    assert "What does case 0 do?" in Sweep(audit, says=()).report()


def test_the_links_a_sweep_lists_reach_the_graph(audit):
    """The brief's own heading, line and command, on a report written by them."""
    (audit.root / "tests").mkdir()
    (audit.root / "tests/test_thing.py").write_text("def test_save():\n    pass\n")
    line = _one(r"^(<from>.*)$")
    for blank, value in (("<from>", "tests/test_thing.py::test_save"), ("<to>", "src/thing.py::save"),
                         ("<type>", "tests"), ("<note>", "one path")):
        line = line.replace(blank, value)
    audit.artifact.parent.mkdir(parents=True, exist_ok=True)
    audit.artifact.write_text("\n".join(["# security", _one(r'"(#+ [^"]*)"'), line, ""]))
    out = subprocess.run(
        ["bash", "-c", _one(r"^(python3 .*)$")], cwd=audit.root, capture_output=True, text=True,
        env={**os.environ, "CLAUDE_PLUGIN_ROOT": audit.daemon["plugin_root"]})
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout)["applied"] == 1, out.stdout
    graph = json.loads((audit.root / "docs/holtz/impact-graph.json").read_text())
    assert [(e["source"], e["target"], e["type"]) for e in graph["edges"]] == [
        ("tests/test_thing.py::test_save", "src/thing.py::save", "tests")]


class TestWhatTheBriefSaysIsWhatTheHookWants:
    def test_the_number_of_reads(self, audit):
        read = ("Read", {"file_path": "src/thing.py"})
        assert "files read. Blocked" in Sweep(audit, tools=[read] * (audit.reads - 1)).report()
        assert "What does case" in Sweep(audit, tools=[read] * audit.reads).report()

    def test_reading_in_the_shell_does_not_count(self, audit):
        shell = [("Bash", {"command": f"{tool} src/thing.py"}) for tool in ("sed -n 1,9p", "cat", "grep -n x")]
        assert re.search(r"sed, cat or grep do not count", _brief())
        assert "0 files read. Blocked" in Sweep(audit, tools=shell * 3).report()

    def test_the_report_file(self, audit):
        agent = Sweep(audit)
        audit.artifact.unlink()
        assert str(audit.artifact) in agent.report()

    def test_naming_what_was_checked(self, audit):
        agent = Sweep(audit)
        assert re.search(r"names? the functions and classes you checked", _brief())
        assert "0 lens keywords" in agent._stop(f"{audit.header}\nAll good.")
