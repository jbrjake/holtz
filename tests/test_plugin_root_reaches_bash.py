"""`$CLAUDE_PLUGIN_ROOT` reaches the agent's Bash (tqdm run-1, postmortem §F6).

Claude Code sets `CLAUDE_PLUGIN_ROOT` for a plugin's hooks and leaves it empty
in the agent's shell, where every skill command and several gate commands
expand it. A SessionStart hook is handed `$CLAUDE_ENV_FILE`, and Claude Code
sources the export lines written there before each Bash command, the main
agent's and every subagent's. That half is the harness's. It was established
against Claude Code 2.1.312 by a probe plugin whose SessionStart hook wrote the
export: a subagent's `echo $CLAUDE_PLUGIN_ROOT | tee` printed the root. These
tests hold holtz's half, `session_start.py` writing a line that bash can
source back into the root, on every session start.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOK = REPO_ROOT / "enforcement" / "hooks" / "session_start.py"

sys.path.insert(0, str(REPO_ROOT / "tests"))
from hook_runner import run_hook  # noqa: E402

pytestmark = [pytest.mark.hook_e2e]

#: A root that only survives the trip if it is quoted for the shell.
ROOT = "/opt/plugins/holtz $HOME 'quoted' dir"


def _session_start(tmp_path: Path, source: str, env_file: Path | None) -> dict:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_ENV_FILE"}
    env["CLAUDE_PLUGIN_ROOT"] = ROOT
    if env_file is not None:
        env["CLAUDE_ENV_FILE"] = str(env_file)
    return run_hook(
        str(HOOK), {"hook_event_name": "SessionStart", "source": source, "cwd": str(tmp_path)},
        cwd=str(tmp_path), env=env,
    )


def _sourced_root(env_file: Path) -> str:
    """What `$CLAUDE_PLUGIN_ROOT` reads in a bash that sourced the file, as Claude Code's does."""
    result = subprocess.run(
        ["bash", "-c", 'unset CLAUDE_PLUGIN_ROOT; source "$1"; printf %s "$CLAUDE_PLUGIN_ROOT"', "_", str(env_file)],
        capture_output=True, text=True, check=True,
    )
    return result.stdout


@pytest.mark.parametrize("source", ["startup", "clear", "compact", "resume", "fork"])
def test_every_session_start_puts_the_root_in_the_agents_shell(tmp_path: Path, source: str) -> None:
    env_file = tmp_path / "sessionstart-hook-0.sh"
    out = _session_start(tmp_path, source, env_file)
    assert out["_returncode"] == 0, out
    assert _sourced_root(env_file) == ROOT


def test_a_terminated_audit_still_gets_the_root(tmp_path: Path) -> None:
    """The export comes before the hook's audit checks, which exit early here."""
    data_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
    data_dir.mkdir(parents=True)
    (data_dir / "terminated").write_text("")
    env_file = tmp_path / "sessionstart-hook-0.sh"
    out = _session_start(tmp_path, "startup", env_file)
    assert out["_returncode"] == 0, out
    assert _sourced_root(env_file) == ROOT


def test_lines_already_in_the_env_file_are_kept(tmp_path: Path) -> None:
    env_file = tmp_path / "sessionstart-hook-0.sh"
    env_file.write_text("export OTHER=kept\n")
    _session_start(tmp_path, "startup", env_file)
    assert env_file.read_text().startswith("export OTHER=kept\n")
    assert _sourced_root(env_file) == ROOT


def test_no_env_file_is_not_an_error(tmp_path: Path) -> None:
    out = _session_start(tmp_path, "startup", None)
    assert out["_returncode"] == 0, out
