"""A run is held to the config it was made under, and an update to holtz ends it.

`sahjhan ledger create` seals the ledger it makes to its config, so a second
config cannot move an audit (ho-2ahqnhv). An update to holtz changes that config
too: the engine then refuses every command on a run made before it, while
`ledger create` still starts the next one. The hooks have to say so. A finished
run is nobody's problem, and an unfinished one must not trap the agent in a
protocol no command can advance (ho-m0q2r0j).

The daemon and the hooks here run on the seeded plugin, which stands for holtz
after the update. The run is made under ``older``, a copy of that plugin's
config that differs by one transition.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tests"))

from hook_runner import run_hook  # noqa: E402
from seeded_plugin import seed  # noqa: E402

#: What sahjhan 0.29.2 prints for a ledger whose config is not its own.
REFUSAL = "config integrity violation"

pytestmark = pytest.mark.slow


class _Project:
    """One audited project, driven under the older config or the updated one."""

    def __init__(self, daemon: dict, older: Path) -> None:
        self.daemon = daemon
        self.root = Path(daemon["project_root"])
        self.older = str(older)
        self.updated = daemon["config_dir"]

    def sah(self, config: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [self.daemon["binary"], "--config-dir", config, *args],
            cwd=self.root, capture_output=True, text=True, timeout=30,
        )

    def ok(self, config: str, *args: str) -> str:
        result = self.sah(config, *args)
        assert result.returncode == 0, f"{args}: {result.stdout}{result.stderr}"
        return result.stdout

    def run_in(self, state: str) -> None:
        """Make run 1 under the older config and leave it in ``state``."""
        self.ok(self.older, "ledger", "create", "--from", "run", "1", "--activate")
        if state == "finalized":
            self.ok(self.older, "transition", "seed_finalized")
        elif state != "idle":
            self.ok(self.older, *seed(state))

    def hook(self, name: str, event: dict) -> dict:
        return run_hook(
            os.path.join(self.daemon["hooks_dir"], name),
            {"cwd": str(self.root), "session_id": "s", **event},
            cwd=str(self.root),
            env={**os.environ, "CLAUDE_PLUGIN_ROOT": self.daemon["plugin_root"]},
        )

    def primer(self) -> str:
        output = self.hook("primer.py", {"prompt": "hi"})
        return output.get("hookSpecificOutput", {}).get("additionalContext", "")

    def freshen(self) -> None:
        """Run the skill's first command, as the agent does, tracker included."""
        command = f'sahjhan --config-dir "{self.updated}" status'
        result = self.sah(self.updated, "status")
        self.hook("protocol_tracker.py", {
            "hook_event_name": "PostToolUse", "tool_name": "Bash",
            "tool_input": {"command": command},
            "tool_response": {"stdout": result.stdout, "stderr": result.stderr},
        })

    def write_denial(self) -> str:
        output = self.hook("pre_tool_hook.py", {
            "hook_event_name": "PreToolUse", "tool_name": "Write",
            "tool_input": {"file_path": str(self.root / "src" / "x.py"), "content": "x"},
        })
        specific = output.get("hookSpecificOutput", {})
        if specific.get("permissionDecision") != "deny":
            return ""
        return specific["permissionDecisionReason"]


@pytest.fixture
def project(seeded_daemon, tmp_path) -> _Project:
    older = tmp_path / "older" / "enforcement"
    shutil.copytree(seeded_daemon["config_dir"], older)
    with open(older / "transitions.toml", "a", encoding="utf-8") as fh:
        fh.write(
            '\n[[transitions]]\nfrom = "idle"\nto = "finalized"\n'
            'command = "seed_finalized"\ngates = []\n'
        )
    return _Project(seeded_daemon, older)


class TestARunIsHeldToItsConfig:
    """ho-2ahqnhv: the engine half, on holtz's own config."""

    def test_a_run_ledger_refuses_another_config(self, project):
        """The move is legal under the second config, and the run is not its."""
        project.run_in("idle")
        ledger = project.root / "docs" / "holtz" / "runs" / "1" / "ledger.jsonl"
        before = ledger.read_bytes()

        refused = project.sah(project.updated, *seed("fix_loop"))
        assert refused.returncode == 2, refused.stdout + refused.stderr
        assert REFUSAL in refused.stderr, refused.stderr
        assert ledger.read_bytes() == before, "a refused command wrote to the ledger"

        # The control: the same move, on the config the run was made under.
        project.ok(project.older, *seed("fix_loop"))

    def test_the_next_run_starts_while_the_last_is_refused(self, project):
        """The way on from a refused run, in the two commands Step 0 teaches."""
        project.run_in("fix_loop")
        assert project.sah(project.updated, "status").returncode == 2
        project.ok(project.updated, "ledger", "create", "--from", "run", "2", "--activate")
        project.ok(project.updated, "transition", "run_start")
        assert "state: recon" in project.ok(project.updated, "status")


@pytest.mark.hook_e2e
class TestAFinishedRunIsSilent:
    """An update after an audit is finished is nothing to report or to block."""

    def test_the_primer_says_nothing(self, project):
        project.run_in("finalized")
        assert project.primer() == ""

    def test_the_primer_says_nothing_with_no_daemon(self, project, monkeypatch, tmp_path):
        """Every ordinary prompt between two audits: no daemon is running."""
        project.run_in("finalized")
        monkeypatch.setenv("SAHJHAN_DAEMON_SOCKET", str(tmp_path / "none.sock"))
        assert project.primer() == ""

    def test_a_source_write_goes_through(self, project):
        project.run_in("finalized")
        project.freshen()
        assert project.write_denial() == ""


@pytest.mark.hook_e2e
class TestAnUnfinishedRunIsReportedAsOver:
    def test_the_primer_names_the_next_run(self, project):
        project.run_in("fix_loop")
        said = project.primer()
        assert "run is over" in said and "'fix_loop'" in said, said
        assert "ledger create --from run N --activate" in said, said
        assert "STOP IMMEDIATELY" not in said, said
        assert "DEGRADED" not in said, said

    def test_the_primer_sends_the_user_to_holtz_start_with_no_daemon(
        self, project, monkeypatch, tmp_path,
    ):
        """The daemon that serves the updated hooks has to be started first."""
        project.run_in("fix_loop")
        monkeypatch.setenv("SAHJHAN_DAEMON_SOCKET", str(tmp_path / "none.sock"))
        said = project.primer()
        assert re.search(r"holtz-stop.*holtz-start", said), said
        assert "STOP IMMEDIATELY" not in said, said

    @pytest.mark.parametrize("fresh", [False, True])
    def test_the_turn_may_end(self, project, fresh):
        """Both routes to the block: the file fallback, and the daemon's cache."""
        project.run_in("fix_loop")
        if fresh:
            project.freshen()
        output = project.hook("stop_hook.py", {"stop_hook_active": False})
        assert output.get("decision") != "block", output
        assert "run is over" in json.dumps(output), output

    def test_a_refused_write_names_the_next_run(self, project):
        project.run_in("fix_loop")
        project.freshen()
        denial = project.write_denial()
        assert REFUSAL in denial, denial
        assert "ledger create --from run N --activate" in denial, denial

    def test_a_run_on_its_own_config_still_holds_the_turn(self, project):
        """The control: nothing changed under this run, so nothing lets it go."""
        project.ok(project.updated, "ledger", "create", "--from", "run", "1", "--activate")
        project.ok(project.updated, *seed("fix_loop"))
        output = project.hook("stop_hook.py", {"stop_hook_active": False})
        assert output.get("decision") == "block", output


@pytest.mark.contract
def test_the_skill_teaches_the_way_on_from_a_refused_run():
    """The resume list is read before any hook has a reason to speak."""
    text = (REPO_ROOT / "skills" / "holtz" / "SKILL.md").read_text(encoding="utf-8")
    resume = text.split("Before starting ANY work", 1)[1].split("## Invocation Modes", 1)[0]
    step = next((ln for ln in resume.splitlines() if REFUSAL in ln), "")
    assert step, f"the resume list never mentions {REFUSAL!r}"
    assert "ledger create --from run N --activate" in step, step
