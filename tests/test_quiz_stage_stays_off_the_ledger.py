"""ho-8d7yrc6 — a staged lens-quiz question never reaches the ledger.

The quiz bank's protection is that it lives in the daemon's vault, and the
ledger can be read with `cat` (#73). Every Bash call is recorded as a
`bash_command` event, and a staging call's command line *is* the question: its
text, its four options, its answer, its anchor and its keywords. The tqdm run-1
postmortem (§F2) counts what recording it verbatim costs: 74 `bash_command`
rows naming `quiz_stage.py`, 71 of them carrying `--answer`.

Each test runs every PostToolUse hook `hooks/hooks.json` registers for Bash, by
subprocess, against a ledger the shipped sahjhan binary initialised, then reads
back every byte under the project's audit directory and every event the daemon
was asked to record. The staging command is the one Step 5 of
`phase-recon.md` teaches, read out of that file, so a change to what the skill
tells the subagent to run is a change to what this file checks.

Two presences keep the absences honest. The question reaches the vault, so the
chain saw a real staging; and the call still leaves one `bash_command` row, so
the recording step ran rather than the hook exiting early. An ordinary command
is found verbatim by the same scan, which shows the scan can see a leak.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import textwrap
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from git_env import scrubbed_env  # noqa: E402
from hook_runner import run_hook  # noqa: E402

pytestmark = pytest.mark.hook_e2e

REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = str(REPO_ROOT / "enforcement")
RECON_DOC = REPO_ROOT / "skills" / "holtz" / "references" / "phase-recon.md"

#: Every field of the staged question, each a value nothing else in a fresh
#: ledger can produce. The answer is C, so the anchored symbol returns OPTIONS[2].
QUESTION = "Which value does frobnicate return qbank-question-7c1e"
OPTIONS = ("qbank-opt-a-7c1e", "qbank-opt-b-7c1e", "qbank-opt-c-7c1e", "qbank-opt-d-7c1e")
SOURCE = "pkg/sentinel.py::frobnicate"
#: Holds an option's text, so its own way into the ledger would be caught too.
EVIDENCE = 'return "qbank-opt-c-7c1e"'
KEYWORDS = ("qbank-kw-one-7c1e", "qbank-kw-two-7c1e", "qbank-kw-three-7c1e")

#: Everything a reader of the ledger must not learn. `--answer` is the
#: postmortem's own measure of a leaked row.
BANK_TEXT = (QUESTION, *OPTIONS, SOURCE, *KEYWORDS, "--answer")

ORDINARY = "echo qbank-ordinary-command-7c1e"


def _taught_staging_command(answer: str = "C") -> str:
    """Step 5's staging command, exactly as taught, with its placeholders filled."""
    text = RECON_DOC.read_text(encoding="utf-8")
    match = re.search(
        r"^ *```\n( *python3 [^\n]*quiz_stage\.py \\\n.*?)\n *```", text, re.M | re.S,
    )
    assert match, f"{RECON_DOC.name} no longer teaches a quiz_stage.py staging block"
    command = textwrap.dedent(match.group(1))
    fills = {
        "<lens>": "component",
        "<q>": QUESTION,
        "<A-D>": answer,
        "<opt1>": OPTIONS[0],
        "<opt2>": OPTIONS[1],
        "<opt3>": OPTIONS[2],
        "<opt4>": OPTIONS[3],
        "path/to/file.py::symbol": SOURCE,
        "<the line of that symbol that decides the answer, copied exactly>": EVIDENCE,
        "<k1>": KEYWORDS[0],
        "<k2>": KEYWORDS[1],
        "<k3>": KEYWORDS[2],
    }
    for placeholder, value in fills.items():
        assert placeholder in command, f"the taught command lost {placeholder!r}"
        command = command.replace(placeholder, value)
    assert "<" not in command, f"an unfilled placeholder is left: {command}"
    return command


def _bash_post_tool_hooks() -> list[str]:
    """The PostToolUse hooks Claude Code runs after a Bash call, from hooks.json."""
    registry = json.loads((REPO_ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    hooks: list[str] = []
    for group in registry["hooks"]["PostToolUse"]:
        matcher = group.get("matcher", "")
        if matcher not in ("", "*") and not re.fullmatch(matcher, "Bash"):
            continue
        for hook in group["hooks"]:
            script = re.search(r"\$\{CLAUDE_PLUGIN_ROOT\}/(\S+\.py)", hook["command"])
            assert script, f"cannot read a script path out of {hook['command']!r}"
            hooks.append(str(REPO_ROOT / script.group(1)))
    assert any(h.endswith("post_tool_hook.py") for h in hooks), hooks
    return hooks


class StagingProject:
    """A live recon audit with a real ledger, and the means to read it back."""

    def __init__(self, root: Path, binary: str, daemon) -> None:
        self.root = root
        self.binary = binary
        self.daemon = daemon

    def run_bash(self, command: str) -> list[dict]:
        """Run ``command`` for real, then hand its PostToolUse event to the chain."""
        env = scrubbed_env(CLAUDE_PLUGIN_ROOT=str(REPO_ROOT))
        ran = subprocess.run(
            ["bash", "-c", command], cwd=self.root, env=env,
            capture_output=True, text=True, timeout=30,
        )
        event = {
            "hook_event_name": "PostToolUse",
            "session_id": "quiz-ledger-test",
            "agent_id": "quiz-generator",
            "agent_type": "general-purpose",
            "tool_name": "Bash",
            "tool_input": {"command": command},
            "tool_response": {
                "stdout": ran.stdout, "stderr": ran.stderr,
                "interrupted": False, "isImage": False,
            },
            "cwd": str(self.root),
        }
        return [
            run_hook(hook, event, cwd=str(self.root), env=env, timeout=30)
            for hook in _bash_post_tool_hooks()
        ]

    def bash_commands(self) -> list[str]:
        result = subprocess.run(
            [self.binary, "--config-dir", CONFIG_DIR, "query",
             "SELECT command FROM events WHERE type='bash_command' ORDER BY seq",
             "--format", "json"],
            cwd=self.root, capture_output=True, text=True, env=scrubbed_env(),
        )
        assert result.returncode == 0, result.stderr or result.stdout
        rows = json.loads(result.stdout) if result.stdout.strip() else []
        return [row["command"] for row in rows]

    def persisted_text(self) -> str:
        """Every byte the audit directory holds, and every event sent to the daemon."""
        parts = []
        for path in sorted((self.root / "docs" / "holtz").rglob("*")):
            if path.is_file():
                parts.append(path.read_bytes().decode("utf-8", errors="replace"))
        parts.extend(json.dumps(event) for event in self.daemon.recorded_events)
        return "\n".join(parts)

    def vault_bank(self) -> list[dict]:
        raw = self.daemon.vault.get("quiz-bank")
        return json.loads(raw) if raw else []


@pytest.fixture
def staging_project(tmp_path, mock_daemon):
    sys.path.insert(0, str(REPO_ROOT / "enforcement" / "hooks"))
    from _resolve import ensure_sahjhan

    binary = ensure_sahjhan()
    if not binary:
        pytest.skip("sahjhan binary not available")

    subprocess.run(
        [binary, "--config-dir", CONFIG_DIR, "init"],
        cwd=tmp_path, check=True, capture_output=True, text=True, env=scrubbed_env(),
    )
    now = datetime.now(timezone.utc).isoformat()  # noqa: UP017
    mock_daemon.state = {
        "active": True,
        "state": "recon",
        "unregistered_commits": {},
        "pattern_analysis_overdue": False,
        "stall": {},
        "last_refresh": now,
        "last_sahjhan_cmd": now,
    }
    # The symbol the question is anchored to, holding the answer, so the
    # courier's freshness check stages it rather than dropping it.
    source = tmp_path / "pkg" / "sentinel.py"
    source.parent.mkdir()
    source.write_text(f'def frobnicate():\n    return "{OPTIONS[2]}"\n', encoding="utf-8")
    return StagingProject(tmp_path, binary, mock_daemon)


def _leaked(text: str) -> list[str]:
    return [secret for secret in BANK_TEXT if secret in text]


class TestAStagedQuestionStaysInTheVault:

    @pytest.mark.parametrize("shape", ["taught", "chained", "variable", "refused"])
    def test_no_bank_text_reaches_the_ledger(self, staging_project, shape):
        """The taught call, behind a `cd &&`, fed from a variable, and refused.

        In `variable` the question text sits in an assignment before the
        script is named, so withholding only the script's own arguments would
        still record it. The refused call (`--answer E`) prints no marker and
        stages nothing, and its command line still carries every other field.
        """
        taught = _taught_staging_command()
        assert f'"{QUESTION}"' in taught
        command = {
            "taught": taught,
            "chained": f"cd {staging_project.root} && {taught}",
            "variable": f'Q="{QUESTION}" && ' + taught.replace(f'"{QUESTION}"', '"$Q"'),
            "refused": _taught_staging_command(answer="E"),
        }[shape]
        outputs = staging_project.run_bash(command)
        assert all(o["_returncode"] == 0 for o in outputs), outputs

        recorded = staging_project.bash_commands()
        assert len(recorded) == 1, (
            f"the call should leave exactly one bash_command row: {recorded}"
        )
        assert "quiz_stage.py" in recorded[0], (
            f"the row should still say what ran: {recorded[0]!r}"
        )
        assert _leaked(staging_project.persisted_text()) == []

        staged = [q["q"] for q in staging_project.vault_bank()]
        assert staged == ([] if shape == "refused" else [QUESTION]), staged


class TestAnOrdinaryCommandIsRecordedVerbatim:

    def test_the_command_text_is_in_the_ledger(self, staging_project):
        outputs = staging_project.run_bash(ORDINARY)
        assert all(o["_returncode"] == 0 for o in outputs), outputs

        assert staging_project.bash_commands() == [ORDINARY]
        assert ORDINARY in staging_project.persisted_text()
