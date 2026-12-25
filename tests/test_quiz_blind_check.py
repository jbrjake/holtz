"""The blind check on the lens-quiz bank (ho-qh1r52e).

An agent with no tools answers the staged questions during recon, and
`quiz_blind_check.py` drops the ones it gets right. The hook runs as a
subprocess, the way Claude Code runs it. `TestOnARealDaemon` walks the whole
taught sequence against the shipped config: stage, check, refill, finalize.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hook_runner import run_hook  # noqa: E402

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib  # type: ignore[no-redef]

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS = REPO_ROOT / "enforcement" / "hooks"
AGENT = REPO_ROOT / "agents" / "quiz-blind-reader.md"

with open(REPO_ROOT / "enforcement" / "protocol.toml", "rb") as _fh:
    LENSES = tomllib.load(_fh)["sets"]["perspective"]["values"]

pytestmark = pytest.mark.hook_e2e

#: A block reason this long was delivered whole (Claude Code 2.1.358). One of
#: 60,000 was cut and saved where the orchestrator can read it.
DELIVERED_WHOLE = 30_000

#: The host ends an agent at its 9th stop in a row that a hook blocks (2.1.358).
HOST_BLOCKS = 8


def question(lens: str, n: int, answer: str = "A", **extra) -> dict:
    return {
        "lens": lens, "q": f"What does {lens} case {n} return?", "a": answer,
        "opts": [f"{lens}-{n}-{letter}" for letter in "wxyz"],
        "source": "src/thing.py::save", "evidence": ["os.replace(tmp, path)"],
        "keywords": ["save", "atomic", "thing"], **extra,
    }


def full_bank(per_lens: int = 5, **extra) -> list[dict]:
    return [question(lens, n, **extra) for lens in LENSES for n in range(per_lens)]


class Reader:
    """The blind reader's side of the exchange, one stop at a time."""

    def __init__(self, cwd: str, hooks: Path | str = HOOKS, **event) -> None:
        self.cwd = cwd
        self.hook = str(Path(hooks) / "quiz_blind_check.py")
        self.event = {"agent_type": "holtz:quiz-blind-reader", **event}

    def stop(self, message: str) -> str:
        """What the hook blocks with, or "" when it lets the agent go."""
        out = run_hook(self.hook, {
            "hook_event_name": "SubagentStop", "cwd": self.cwd,
            "last_assistant_message": message, **self.event,
        }, cwd=self.cwd, timeout=30)
        assert out["_returncode"] == 0, out
        assert out.get("decision", "block") == "block", out
        return out.get("reason", "")

    @staticmethod
    def answers(posed: str, letters: str) -> str:
        """`letters` for the posed batch, repeating to its length."""
        header = re.search(r"^(ANSWERS [0-9a-f]{8}:)", posed, re.M)
        assert header, posed
        count = len(re.findall(r"^\d+\. ", posed, re.M))
        given = (letters * count)[:count]
        return header.group(1) + " " + " ".join(f"{i}{x}" for i, x in enumerate(given, 1))

    def take(self, letters: str) -> str:
        """Run a whole check, answering every batch alike. The line it ends with."""
        reply = self.stop("Ready.")
        for _ in range(HOST_BLOCKS):
            if "BLIND CHECK:" in reply:
                line = reply.splitlines()[-1]
                assert self.stop(line) == ""
                return line
            reply = self.stop(self.answers(reply, letters))
        raise AssertionError(f"still going after {HOST_BLOCKS} blocks: {reply[:200]}")


@pytest.fixture
def vault(mock_daemon):
    class Vault:
        events = mock_daemon.recorded_events

        @property
        def bank(self) -> list[dict]:
            return json.loads(mock_daemon.vault.get("quiz-bank", "[]"))

        @bank.setter
        def bank(self, bank: list[dict]) -> None:
            mock_daemon.vault["quiz-bank"] = json.dumps(bank).encode()

        @property
        def checks(self) -> list[dict]:
            return [e["fields"] for e in self.events if e["event_type"] == "quiz_blind_check"]

    return Vault()


class TestTheReaderHasNoTools:
    def test_its_frontmatter_says_so(self):
        """`tools:` left out would mean every tool."""
        front = AGENT.read_text(encoding="utf-8").split("---")[1]
        assert re.search(r"^tools: \[\]$", front, re.M), front

    def test_it_runs_on_the_model_that_will_sit_the_quiz(self):
        front = AGENT.read_text(encoding="utf-8").split("---")[1]
        assert "model:" not in front

    def test_a_reader_that_used_a_tool_is_not_graded(self, tmp_path, vault):
        vault.bank = full_bank()
        transcript = tmp_path / "agent.jsonl"
        transcript.write_text(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Read", "input": {"file_path": "src/thing.py"}},
        ]}}) + "\n", encoding="utf-8")
        reader = Reader(str(tmp_path), agent_transcript_path=str(transcript))
        assert "used a tool" in reader.stop("Ready.")
        assert vault.bank == full_bank() and vault.checks == []

    @pytest.mark.parametrize("block", [
        {"type": "text", "text": "Ready."},
        {"type": "tool_use", "name": "SubagentHandback", "input": {"message": "Ready."}},
    ])
    def test_reporting_is_not_using_a_tool(self, tmp_path, vault, block):
        """In auto mode the host gives every subagent `SubagentHandback` to report
        with, whatever its frontmatter says (Claude Code 2.1.358)."""
        vault.bank = full_bank()
        transcript = tmp_path / "agent.jsonl"
        transcript.write_text(json.dumps({"type": "assistant", "message": {"content": [
            block]}}) + "\n", encoding="utf-8")
        assert "ANSWERS" in Reader(
            str(tmp_path), agent_transcript_path=str(transcript)).stop("Ready.")


class TestGrading:
    def test_right_answers_leave_and_the_rest_are_marked(self, tmp_path, vault):
        vault.bank = [question("security", n, a) for n, a in enumerate("ABCAD")]
        reader = Reader(str(tmp_path))
        reader.stop(reader.answers(reader.stop("Ready."), "A"))
        assert [(q["q"], q["checked"]) for q in vault.bank] == [
            (question("security", n)["q"], True) for n in (1, 2, 4)]
        assert [(c["asked"], c["guessed"], c["unchecked"]) for c in vault.checks] == [
            ("5", "2", "0")]

    def test_a_checked_question_is_not_asked_again(self, tmp_path, vault):
        kept = question("security", 0, checked=True)
        vault.bank = [kept, question("security", 1, "B")]
        reader = Reader(str(tmp_path))
        posed = reader.stop("Ready.")
        assert "case 1" in posed and "case 0" not in posed
        reader.stop(reader.answers(posed, "A"))
        assert vault.bank[0] == kept

    @pytest.mark.parametrize("reply", [
        "ANSWERS {token}: 1A 2A 3A",
        "ANSWERS 00000000: 1A 2A 3A 4A 5A",
        "1A 2A 3A 4A 5A",
        "I cannot answer without seeing the code.",
    ])
    def test_a_batch_not_answered_in_full_is_asked_again(self, tmp_path, vault, reply):
        """A question left out would otherwise be kept as one nobody can guess."""
        vault.bank = before = [question("security", n) for n in range(5)]
        reader = Reader(str(tmp_path))
        posed = reader.stop("Ready.")
        token = re.search(r"ANSWERS (\w+)", posed).group(1)
        assert reader.stop(reply.format(token=token)) == posed
        assert vault.bank == before and vault.checks == []

    def test_answers_are_read_through_markdown(self, tmp_path, vault):
        vault.bank = [question("security", n, a) for n, a in enumerate("AB")]
        reader = Reader(str(tmp_path))
        token = re.search(r"ANSWERS (\w+)", reader.stop("Ready.")).group(1)
        reader.stop(f"**ANSWERS {token}:**\n1: **A**\n2. C\n")
        assert [q["a"] for q in vault.bank] == ["B"]

    def test_the_token_does_not_carry_the_answers(self, tmp_path, vault):
        posed = []
        for answer in "AB":
            vault.bank = [question("security", 0, answer)]
            posed.append(Reader(str(tmp_path)).stop("Ready."))
        assert posed[0] == posed[1]


class TestTheQuestionsStayWithTheReader:
    def test_a_large_bank_is_asked_in_blocks_the_host_delivers_whole(self, tmp_path, vault):
        vault.bank = full_bank(per_lens=10, answer="B")
        for q in (bank := vault.bank):
            q["opts"] = [opt + " x" * 100 for opt in q["opts"]]
        vault.bank = bank
        reader, asked = Reader(str(tmp_path)), []
        reply = reader.stop("Ready.")
        for _ in range(HOST_BLOCKS):
            if "BLIND CHECK:" in reply:
                break
            assert len(reply) < DELIVERED_WHOLE
            asked += re.findall(r"^\d+\. (What .*?\?)", reply, re.M)
            reply = reader.stop(reader.answers(reply, "A"))
        assert len(vault.checks) > 2
        assert sorted(asked) == sorted(q["q"] for q in bank)
        assert [c["unchecked"] for c in vault.checks][-1] == "0"

    def test_neither_the_report_nor_the_ledger_has_question_text(self, tmp_path, vault):
        vault.bank = full_bank()
        line = Reader(str(tmp_path)).take("AB")
        said = line + json.dumps(vault.events)
        assert "What does" not in said and "-w" not in said, said

    def test_the_lens_quiz_hook_lets_the_reader_pass(self, tmp_path, vault):
        """Both hooks run on every SubagentStop."""
        vault.bank = full_bank()
        reader = Reader(str(tmp_path))
        reply = reader.stop("Ready.")
        for message in ("Ready.", reader.answers(reply, "A"), Reader(str(tmp_path)).take("B")):
            out = run_hook(str(HOOKS / "lens_quiz.py"), {
                "cwd": str(tmp_path), "last_assistant_message": message,
                "agent_type": "holtz:quiz-blind-reader",
            }, cwd=str(tmp_path))
            assert out.get("_empty"), (message, out)


def test_a_sweep_is_asked_only_checked_questions(tmp_path, vault):
    """One staged after the bank was finalized never met the blind check."""
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "thing.py").write_text("def save(path):\n    os.replace(tmp, path)\n")
    artifact = tmp_path / "docs" / "holtz" / "audit" / "lens-security.md"
    artifact.parent.mkdir(parents=True)
    artifact.write_text("- src/thing.py: save() replaces the file atomically, nothing found.\n")
    vault.bank = [question("security", 0, checked=True), question("security", 1)]
    out = run_hook(str(HOOKS / "lens_quiz.py"), {
        "cwd": str(tmp_path), "last_assistant_message": "LENS: security\nsave() is atomic.",
    }, cwd=str(tmp_path), timeout=30)
    assert "case 0" in out["reason"] and "case 1" not in out["reason"], out


class TestOtherAgentsAreLeftAlone:
    @pytest.mark.parametrize("agent", ["general-purpose", "holtz:justine", "", None])
    def test_only_the_blind_reader_is_asked(self, tmp_path, vault, agent):
        vault.bank = full_bank()
        assert Reader(str(tmp_path), agent_type=agent).stop("Ready.") == ""

    def test_the_bare_name_is_the_same_agent(self, tmp_path, vault):
        vault.bank = full_bank()
        assert "ANSWERS" in Reader(str(tmp_path), agent_type="quiz-blind-reader").stop("Ready.")


class TestADaemonThatWillNotAnswer:
    def test_the_reader_is_told_to_say_so(self, tmp_path, vault, monkeypatch):
        monkeypatch.setenv("SAHJHAN_DAEMON_SOCKET", str(tmp_path / "dead.sock"))
        reader = Reader(str(tmp_path))
        line = reader.stop("Ready.").splitlines()[-1]
        assert line.startswith("BLIND CHECK: stopped.")
        assert reader.stop(line) == ""


def _bank_status(bank: list[dict], checks: int) -> tuple[bool, str]:
    """`bank_status` in a process of its own: two `_common.py` share a name."""
    out = subprocess.run(
        [sys.executable, "-c",
         "import json,sys; sys.path.insert(0, sys.argv[1]); from quiz_blind_check import bank_status;"
         "print(json.dumps(bank_status(*json.load(sys.stdin))))", str(HOOKS)],
        input=json.dumps([bank, checks]), capture_output=True, text=True, timeout=30,
    )
    assert out.returncode == 0, out.stderr
    ready, sentence = json.loads(out.stdout)
    return ready, sentence


class TestWhenABankIsReady:
    def test_an_unchecked_question_holds_it(self):
        bank = full_bank(checked=True)
        del bank[7]["checked"]
        ready, said = _bank_status(bank, 9)
        assert not ready and said.startswith("1 questions have not been")

    def test_a_short_lens_holds_it_and_is_named_with_its_count(self):
        bank = full_bank(checked=True)
        del bank[0:2]
        ready, said = _bank_status(bank, 2)
        assert not ready and f"needed: {LENSES[0]} 2. Stage" in said

    def test_after_the_third_check_a_short_lens_is_accepted_and_named(self):
        bank = full_bank(checked=True)
        del bank[0:2]
        ready, said = _bank_status(bank, 3)
        assert ready and f"{LENSES[0]} 3." in said

    def test_a_lens_with_no_question_is_never_accepted(self):
        """`set complete perspective` wants a passed quiz from every lens."""
        ready, said = _bank_status(full_bank(checked=True)[5:], 99)
        assert not ready and f"needed: {LENSES[0]} 5. Stage" in said

    def test_a_full_bank_is_ready_after_one_check(self):
        assert _bank_status(full_bank(checked=True), 1) == (True, "Ready to finalize.")


@pytest.mark.slow
class TestOnARealDaemon:
    """The taught sequence, on the shipped config in recon."""

    @pytest.fixture
    def run(self, real_daemon):
        root = Path(real_daemon["project_root"])
        (root / "src").mkdir()
        (root / "src" / "thing.py").write_text(
            "import os\n\n\ndef save(path):\n    os.replace(tmp, path)\n", encoding="utf-8")

        class Run:
            cwd = str(root)

            def sah(self, *args: str) -> str:
                out = subprocess.run(
                    [real_daemon["binary"], "--config-dir", real_daemon["config_dir"], *args],
                    cwd=root, capture_output=True, text=True)
                assert out.returncode == 0, out.stdout + out.stderr
                return out.stdout

            def bash(self, *lines: str) -> str:
                out = run_hook(str(HOOKS / "quiz_capture.py"), {
                    "tool_name": "Bash", "tool_input": {"command": "quiz_stage.py"},
                    "tool_response": {"stdout": "\n".join(lines), "stderr": ""},
                    "cwd": self.cwd,
                }, cwd=self.cwd, timeout=60)
                return out.get("hookSpecificOutput", {}).get("additionalContext", "")

            def stage(self, bank: list[dict]) -> None:
                assert self.bash(*("QUIZ-QUESTION: " + json.dumps(q) for q in bank)) == ""

            def finalize(self) -> str:
                return self.bash("QUIZ-BANK-FINALIZE:")

            def check(self, letters: str) -> str:
                return Reader(self.cwd).take(letters)

            def rows(self, sql: str) -> list[dict]:
                return json.loads(self.sah("query", sql, "--format", "json"))

        run = Run()
        run.sah("transition", "run_start")
        return run

    def test_stage_check_refill_check_finalize(self, run):
        assert "NOT finalized" in run.finalize()

        run.stage(full_bank(answer="B")[:-1] + [question(LENSES[-1], 4, "A")])
        assert "65 questions have not been through the blind check" in run.finalize()

        line = run.check("A")
        assert f"needed: {LENSES[-1]} 1. Stage" in line
        assert f"needed: {LENSES[-1]} 1. Stage" in run.finalize()

        run.stage([question(LENSES[-1], 5, "C", checked=True)])
        assert "1 questions have not been through" in run.finalize(), "the writer's own mark"

        assert run.check("A") == "BLIND CHECK: Ready to finalize."
        assert run.finalize() == ""
        assert run.rows(
            "SELECT question_count, lens_count FROM events WHERE type='quiz_bank_generated'"
        ) == [{"question_count": "65", "lens_count": "13"}]
        assert run.rows(
            "SELECT asked, guessed, unchecked, recorded_by FROM events "
            "WHERE type='quiz_blind_check' ORDER BY seq"
        ) == [
            {"asked": a, "guessed": g, "unchecked": "0",
             "recorded_by": "hook:hooks/quiz_blind_check.py"}
            for a, g in (("65", "1"), ("1", "0"))
        ]

    def test_a_reader_that_guesses_everything_still_ends_with_a_bank(self, run):
        """The worst case the escape has to cover: nothing is ever hard to guess."""
        for n, said in enumerate((
            f"needed: {LENSES[0]} 5, ", f"needed: {LENSES[0]} 5, ",
            f"Ready to finalize after 3 checks, with fewer than 5 questions for: {LENSES[0]} 1, ",
        )):
            run.stage([question(lens, n) for lens in LENSES])
            assert said in run.check("A")
        assert run.finalize() == ""
        assert run.rows(
            "SELECT question_count, lens_count FROM events WHERE type='quiz_bank_generated'"
        ) == [{"question_count": "13", "lens_count": "13"}]
