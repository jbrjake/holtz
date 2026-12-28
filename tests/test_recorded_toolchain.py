"""The lint command and interpreter recon records, and the gates that use them.

An `export` in one Bash call does not reach the next, so a target's linter
cannot come from the environment. Recon records it in `toolchain_recorded`, and
`run_lint.py` runs it for `set complete perspective` and `converge`.

The agent wrote that command, and `sahjhan status` evaluates gates, so the other
half here is that no hook runs it: hooks are outside the agent's sandbox.
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import time
import tomllib
from pathlib import Path

import pytest

from git_env import scrubbed_env
from seeded_plugin import seed

REPO_ROOT = Path(__file__).resolve().parent.parent
RECON_DOC = REPO_ROOT / "skills" / "holtz" / "references" / "phase-recon.md"
HOOKS_DIR = REPO_ROOT / "enforcement" / "hooks"
sys.path.insert(0, str(REPO_ROOT / "enforcement" / "scripts"))

import run_lint  # noqa: E402

#: The two transitions with a lint gate, and a state each is evaluated in.
LINTED = {
    "fix_loop": ("set complete perspective", "current_perspective=security"),
    "final_sweep": ("converge",),
}


class _Audit:
    """A run in recon, on a daemon that can be seeded into any state."""

    def __init__(self, daemon: dict) -> None:
        self.daemon = daemon
        self.root = Path(daemon["project_root"])
        self.env = {**os.environ, "CLAUDE_PLUGIN_ROOT": daemon["plugin_root"]}
        self.sah("ledger", "create", "--from", "run", "1", "--activate")
        self.sah("transition", "run_start")

    def sah(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [self.daemon["binary"], "--config-dir", self.daemon["config_dir"], *args],
            cwd=self.root, env=self.env, capture_output=True, text=True, timeout=60,
        )
        assert result.returncode == 0 or not check, f"{args}\n{result.stdout}{result.stderr}"
        return result

    def record(self, lint: str = "none", python: str = "python3", check: bool = True):
        return self.sah(
            "event", "toolchain_recorded", "--field", "project=t", "--field", "run=1",
            "--field", "auditor=holtz", "--field", f"lint={lint}", "--field", f"python={python}",
            check=check,
        )

    def gate(self, needle: str, *transition: str) -> str:
        """One gate's lines in `gate check`: its own, and the detail under it."""
        out = self.sah("gate", "check", *transition, check=False).stdout
        lines = out.splitlines()
        marks = [n for n, line in enumerate(lines) if re.match(r"\s*[✓✗?]", line)]
        starts = [n for n in marks if needle in lines[n]]
        assert len(starts) == 1, f"{len(starts)} gates name {needle!r}:\n{out}"
        end = next((n for n in marks if n > starts[0]), len(lines))
        return "\n".join(lines[starts[0]:end])

    def lint_gate(self, state: str) -> str:
        return self.gate("run_lint.py", *LINTED[state])

    def recon_gate(self) -> str:
        return self.gate("run_lint.py", "recon_complete")

    def script(self, name: str, *args: str, cwd: Path | None = None):
        return subprocess.run(
            [sys.executable, os.path.join(self.daemon["scripts_dir"], name), *args],
            cwd=cwd or self.root, env=self.env, capture_output=True, text=True, timeout=120,
        )

    def hook(self, name: str, event: dict) -> str:
        result = subprocess.run(
            [sys.executable, os.path.join(self.daemon["hooks_dir"], name)],
            input=json.dumps({"cwd": str(self.root), **event}),
            env=self.env, capture_output=True, text=True, timeout=60,
        )
        assert result.returncode == 0, result.stderr
        return result.stdout


@pytest.fixture
def audit(seeded_daemon) -> _Audit:
    return _Audit(seeded_daemon)


@pytest.mark.slow
@pytest.mark.integration
@pytest.mark.parametrize("state", LINTED)
class TestTheLintGate:
    def test_it_runs_the_recorded_command_in_the_project(self, audit, state):
        audit.record("test -f setup.cfg && echo linted > 'lint out'")
        audit.sah(*seed(state))
        assert "✗" in audit.lint_gate(state)
        (audit.root / "setup.cfg").write_text("", encoding="utf-8")
        assert "✓" in audit.lint_gate(state)
        assert (audit.root / "lint out").read_text(encoding="utf-8") == "linted\n"

    def test_a_refusal_shows_what_the_linter_said(self, audit, state):
        # Not spelled out in the command, which a refusal quotes too.
        audit.record("printf 'app.py:%d:1: E%d\\n' 3 302; exit 1")
        audit.sah(*seed(state))
        shown = audit.lint_gate(state)
        assert "✗" in shown
        assert "app.py:3:1: E302" in shown

    def test_a_report_longer_than_a_pipe_still_ends(self, audit, state):
        """sahjhan reads a gate's output once the command has ended."""
        audit.record("seq 1 40000; printf 'Found %d errors\\n' 40000; exit 1")
        audit.sah(*seed(state))
        shown = audit.lint_gate(state)
        assert "timed out" not in shown
        assert "Found 40000 errors" in shown
        assert "exited 1\n" in shown + "\n"

    def test_a_project_with_no_linter_passes(self, audit, state):
        audit.record("none")
        audit.sah(*seed(state))
        assert "✓" in audit.lint_gate(state)

    def test_the_last_one_recorded_in_recon_counts(self, audit, state):
        audit.record("true")
        audit.record("false")
        audit.sah(*seed(state))
        audit.record("true")
        assert "✗" in audit.lint_gate(state), "recorded after recon, so it changes nothing"

    def test_nothing_recorded_fails_and_names_the_event(self, audit, state):
        audit.sah(*seed(state))
        shown = audit.lint_gate(state)
        assert "✗" in shown
        assert "sahjhan event toolchain_recorded" in shown


@pytest.mark.slow
@pytest.mark.integration
class TestReconRecordsIt:
    def test_recon_ends_only_once_the_taught_command_has_run(self, audit):
        refused = audit.recon_gate()
        assert "✗" in refused
        assert "`sahjhan event toolchain_recorded`" in refused

        taught = [
            line for line in RECON_DOC.read_text(encoding="utf-8").splitlines()
            if line.startswith("sahjhan") and "event toolchain_recorded" in line
        ]
        assert len(taught) == 1, taught
        command = taught[0].replace("<project>", "t").replace("run=N", "run=1")
        assert "<" not in command, f"an unfilled placeholder: {command}"
        command, lints = re.subn(r'lint="[^"]+"', 'lint="true"', command)
        assert lints == 1, "the example's linter need not be installed here"
        subprocess.run(
            command.replace("sahjhan ", f"{audit.daemon['binary']} ", 1),
            shell=True, check=True, cwd=audit.root, env=audit.env, timeout=60,
        )
        assert "✓" in audit.recon_gate()

    @pytest.mark.parametrize(("lint", "python"), [
        ("", "python3"),
        ("  ", "python3"),
        ("ruff check .\nmypy .", "python3"),
        ("none", ""),
        ("none", "bin/python"),
        ("none", "poetry run python"),
        ("none", "/opt/env/bin/"),
    ])
    def test_a_value_no_gate_could_use_is_refused(self, audit, lint, python):
        assert audit.record(lint, python, check=False).returncode != 0

    @pytest.mark.parametrize(("lint", "said"), [
        ("none", "**Lint:** not checked, recon recorded no linter\n"),
        ("flake8 'src' && mypy <a>", "**Lint:** `flake8 'src' && mypy <a>`\n"),
    ])
    def test_the_reports_say_what_lint_was(self, audit, lint, said):
        audit.record("true")
        audit.record(lint)
        audit.sah(*seed("fix_loop"))
        audit.record("swapped after recon")
        audit.sah("render")
        for name in ("STATUS.md", "SUMMARY.md"):
            text = (audit.root / "docs" / "holtz" / name).read_text(encoding="utf-8")
            assert said in text, f"{name}\n{text}"
            assert text.count("**Lint:**") == 1, name


@pytest.mark.slow
@pytest.mark.integration
class TestReconTriesIt:
    """What no later gate could use is refused while it can be corrected."""

    @pytest.mark.parametrize("lint", [
        "python3 -m nosuchlinter .", "nosuchlinter .", "./nosuch/ruff check .",
    ])
    def test_a_linter_that_does_not_start_is_refused(self, audit, lint):
        audit.record(lint)
        refused = audit.recon_gate()
        assert "✗" in refused
        assert f"`{lint}` did not start: " in refused
        audit.record("true")
        assert "✓" in audit.recon_gate(), "recording it again corrects it"

    @pytest.mark.parametrize("lint", [
        "echo 'app.py:3:1: E302'; exit 1",
        "echo 'app.py:3:1: E302'; echo 'plugin x not found' >&2; exit 1",
        "echo 'would reformat app.py' >&2; exit 1",
        "none",
    ], ids=["on stdout", "and a warning", "on stderr", "none"])
    def test_lint_errors_do_not_keep_a_run_in_recon(self, audit, lint):
        audit.record(lint)
        assert "✓" in audit.recon_gate()

    def test_an_interpreter_has_to_run_pytest(self, audit, tmp_path):
        subprocess.run(
            [sys.executable, "-m", "venv", "--without-pip", str(tmp_path / "bare")],
            check=True, timeout=60,
        )
        shim = tmp_path / "shim"
        shim.write_text(f'#!/bin/sh\nexec {sys.executable} "$@"\n', encoding="utf-8")
        shim.chmod(0o755)
        for python, why in (
            (tmp_path / "bare" / "bin" / "python", "does not run pytest"),
            (shim, "is not a compiled executable"),
            (tmp_path / "gone", "cannot be read"),
        ):
            audit.record(python=str(python))
            refused = audit.recon_gate()
            assert "✗" in refused, python
            assert why in refused, python
        audit.record(python=sys.executable)
        assert "✓" in audit.recon_gate()


class TestTheTimeALinterGets:
    def test_a_slow_one_is_stopped_with_all_it_started(self, tmp_path, monkeypatch):
        monkeypatch.setattr(run_lint, "RECON_LIMIT", 1)
        monkeypatch.setattr(run_lint, "GATE_LIMIT", 1)
        lint = "(sleep 3; touch late) & wait"
        began = time.monotonic()
        assert run_lint.unusable(lint, "python3", str(tmp_path)) == (
            f"`{lint}` did not finish in 1 seconds"
        )
        assert run_lint.lint_problem(lint, str(tmp_path)) == (
            f"`{lint}` did not finish in 1 seconds"
        )
        assert time.monotonic() - began < 3, "it waited for what the linter started"
        time.sleep(3)
        assert not (tmp_path / "late").exists()

    def test_recon_asks_for_more_speed_than_the_gates_need(self):
        assert run_lint.RECON_LIMIT * 2 <= run_lint.GATE_LIMIT

    def test_the_engine_waits_longer_than_the_script_does(self):
        """The engine kills the script and leaves the linter running."""
        config = tomllib.loads(
            (REPO_ROOT / "enforcement" / "transitions.toml").read_text(encoding="utf-8")
        )
        waits = {
            t["command"]: g["timeout"]
            for t in config["transitions"] for g in t.get("gates", [])
            if "run_lint.py" in g.get("cmd", "")
        }
        # Recon tries the interpreter and then the linter.
        longest = max(run_lint.GATE_LIMIT, 2 * run_lint.RECON_LIMIT)
        assert set(waits) == {"recon_complete", "set complete perspective", "converge"}
        assert min(waits.values()) > longest

    def test_a_bare_python3_is_not_tried(self, tmp_path, monkeypatch):
        """A project without pytest can still be audited."""
        monkeypatch.setattr(run_lint, "_run", None)
        assert run_lint.unusable("none", "python3", str(tmp_path)) is None


@pytest.mark.slow
@pytest.mark.integration
class TestTheSuiteRunsUnderTheRecordedInterpreter:
    def test_from_the_checkout_and_from_a_fixers_worktree(self, audit, tmp_path):
        def git(*args: str) -> None:
            subprocess.run(["git", *args], cwd=audit.root, check=True,
                           capture_output=True, env=scrubbed_env())

        (audit.root / "test_app.py").write_text("def test_ok():\n    pass\n", encoding="utf-8")
        git("init", "-q")
        git("add", "test_app.py")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "suite")
        worktree = tmp_path / "wt"
        git("worktree", "add", "-q", "--detach", str(worktree), "HEAD")

        audit.record(python=sys.executable)
        audit.sah(*seed("fix_loop"))
        audit.record(python="/swapped/after/recon")
        for where in (audit.root, worktree):
            result = audit.script("verify_suite.py", "--record", cwd=where)
            assert result.returncode == 0, result.stdout + result.stderr
            evidence = json.loads(result.stdout.split("SUITE-GREEN:", 1)[1])
            assert evidence["python"] == sys.executable, where


@pytest.mark.slow
@pytest.mark.integration
@pytest.mark.parametrize("state", ["recon", *LINTED])
class TestNoHookRunsTheRecordedCommand:
    """A hook runs outside the sandbox the agent's own commands are held in."""

    @pytest.fixture
    def trap(self, audit, state) -> Path:
        """Recon recorded a command that leaves a file wherever it runs."""
        audit.record("touch ran")
        if state != "recon":
            audit.sah(*seed(state))
        return audit.root / "ran"

    def test_the_agents_own_status_does_run_it(self, audit, state, trap):
        """What makes the two below mean something."""
        audit.sah("status")
        assert trap.exists()

    def test_the_primer_does_not(self, audit, state, trap):
        said = audit.hook("primer.py", {
            "hook_event_name": "UserPromptSubmit", "prompt": "go on",
        })
        assert f"Current state: {state}" in said, "it got past `sahjhan status`"
        assert "Available transitions:" in said, "and the gates were evaluated"
        assert not trap.exists()

    def test_the_session_start_hook_does_not(self, audit, state, trap):
        audit.hook("session_start.py", {
            "hook_event_name": "SessionStart", "source": "clear",
        })
        rows = json.loads(audit.sah(
            "query", "SELECT source FROM events WHERE type='context_reset'", "--format", "json",
        ).stdout)
        assert [row["source"] for row in rows] == ["clear"], "it got past `sahjhan status`"
        assert not trap.exists()


def _status_calls(source: str) -> list[ast.List]:
    """Every argv literal that runs `sahjhan … status`."""
    return [
        node for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.List)
        and any(isinstance(e, ast.Constant) and e.value == "--config-dir" for e in node.elts)
        and any(isinstance(e, ast.Constant) and e.value == "status" for e in node.elts)
    ]


def test_every_hook_that_asks_for_status_keeps_the_gates_from_running_it():
    """The primer needs the gates' answers, so it marks itself. The rest skip them."""
    gated = {}
    for path in sorted(HOOKS_DIR.glob("*.py")):
        for call in _status_calls(path.read_text(encoding="utf-8")):
            skips = any(isinstance(e, ast.Constant) and e.value == "--no-gates" for e in call.elts)
            gated.setdefault(path.name, []).append(not skips)
    assert gated == {
        "primer.py": [True],
        "protocol_tracker.py": [False],
        "session_start.py": [False],
        "stop_hook.py": [False],
    }
    assert "IN_HOOK: \"1\"" in (HOOKS_DIR / "primer.py").read_text(encoding="utf-8")
