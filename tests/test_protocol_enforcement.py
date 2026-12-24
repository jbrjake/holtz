"""Tests for protocol enforcement hooks."""
from __future__ import annotations

import os
import sys

import pytest

pytestmark = pytest.mark.hook_e2e

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
sys.path.insert(0, os.path.join(REPO_ROOT, "tests"))

from test_sahjhan_integration import run_enforcement_hook  # noqa: E402


def _force_no_binary(tmp_path):
    """Create bootstrap cooldown marker so ensure_sahjhan() returns None fast.

    Without this, ensure_sahjhan() would attempt an HTTP download, adding
    latency and flakiness. The cooldown marker makes it return None immediately.
    """
    import time
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    (bin_dir / ".sahjhan-bootstrap-failed").write_text(str(time.time()))


class TestPreToolHookFailClosed:
    """Issue #39: pre_tool_hook blocks when daemon unreachable during active audit."""

    def test_blocks_when_binary_unavailable_and_fresh(self, tmp_path, mock_daemon):
        """Sahjhan binary missing + fresh enforcement → block."""
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)
        _force_no_binary(tmp_path)

        event = {
            "tool_name": "Edit",
            "tool_input": {"file_path": str(tmp_path / "src" / "app.py")},
            "cwd": str(tmp_path),
        }
        env = dict(os.environ)
        env["CLAUDE_PLUGIN_ROOT"] = str(tmp_path)
        code, output, _ = run_enforcement_hook(
            "pre_tool_hook.py", event, cwd=str(tmp_path), env=env,
        )
        assert code == 0
        hook_output = output.get("hookSpecificOutput", {})
        assert hook_output.get("permissionDecision") == "deny"
        assert "ENFORCEMENT DEGRADED" in hook_output.get("permissionDecisionReason", "")

    def test_allows_when_binary_unavailable_and_stale(self, tmp_path, mock_daemon):
        """Sahjhan binary missing + stale enforcement → allow."""
        from _protocol_cache import empty_cache, write_cache
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"  # stale
        write_cache(str(tmp_path), cache)
        _force_no_binary(tmp_path)

        event = {
            "tool_name": "Edit",
            "tool_input": {"file_path": str(tmp_path / "src" / "app.py")},
            "cwd": str(tmp_path),
        }
        env = dict(os.environ)
        env["CLAUDE_PLUGIN_ROOT"] = str(tmp_path)
        code, output, _ = run_enforcement_hook(
            "pre_tool_hook.py", event, cwd=str(tmp_path), env=env,
        )
        assert code == 0
        assert output.get("hookSpecificOutput", {}).get("permissionDecision") == "allow"

    def test_allows_when_binary_unavailable_and_no_audit(self, tmp_path):
        """Sahjhan binary missing + no active audit → allow."""
        _force_no_binary(tmp_path)

        event = {
            "tool_name": "Edit",
            "tool_input": {"file_path": str(tmp_path / "src" / "app.py")},
            "cwd": str(tmp_path),
        }
        env = dict(os.environ)
        env["CLAUDE_PLUGIN_ROOT"] = str(tmp_path)
        code, output, _ = run_enforcement_hook(
            "pre_tool_hook.py", event, cwd=str(tmp_path), env=env,
        )
        assert code == 0
        assert output.get("hookSpecificOutput", {}).get("permissionDecision") == "allow"


class TestProtocolCache:
    """Tests for _protocol_cache.py shared module."""

    def test_read_cache_daemon_unreachable(self, tmp_path):
        """Returns None when daemon is unreachable (fail-open)."""
        from _protocol_cache import read_cache
        assert read_cache(str(tmp_path)) is None

    def test_read_perspectives_total_narrow_exception(self, monkeypatch):
        """BH-009: Only OSError and TOML decode errors caught, not programming bugs."""
        import _protocol_cache
        try:
            import tomllib
        except ModuleNotFoundError:
            import tomli as tomllib  # type: ignore[no-redef]
        # Patch tomllib.load to raise AttributeError (simulates a programming bug)
        original_load = tomllib.load
        monkeypatch.setattr(tomllib, "load", lambda f: (_ for _ in ()).throw(AttributeError("bug")))
        import pytest
        with pytest.raises(AttributeError, match="bug"):
            _protocol_cache._read_perspectives_total()
        monkeypatch.setattr(tomllib, "load", original_load)

    def test_write_and_read_cache(self, tmp_path, mock_daemon):
        """Round-trip write then read."""
        from _protocol_cache import empty_cache, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["unregistered_commits"] = ["abc1234"]
        write_cache(str(tmp_path), cache)
        loaded = read_cache(str(tmp_path))
        assert loaded is not None
        assert loaded["state"] == "fix_loop"
        assert loaded["unregistered_commits"] == ["abc1234"]

    def test_detect_git_commit(self):
        """Detects git commit commands."""
        from _protocol_cache import is_git_commit
        assert is_git_commit("git commit -m 'fix: stuff'")
        assert is_git_commit("git add . && git commit -m 'feat: x'")
        assert not is_git_commit("git commit --amend")
        assert not is_git_commit("git status")
        assert not is_git_commit("git log --oneline")

    def test_git_commit_no_false_positives(self):
        """BH-012: git commit inside echo/comments/strings must not match."""
        from _protocol_cache import is_git_commit
        assert not is_git_commit('echo "git commit -m foo"')
        assert not is_git_commit("# git commit -m 'fix: stuff'")
        assert not is_git_commit("python -c 'os.system(\"git commit\")'")

    def test_git_commit_with_env_prefix(self):
        """BH-005 run 29: env-prefix git commit must be detected."""
        from _protocol_cache import is_git_commit
        assert is_git_commit("VAR=x git commit -m 'fix: stuff'")
        assert is_git_commit("FOO=bar BAZ=1 git commit -m 'test'")
        assert not is_git_commit("VAR=x git commit --amend")

    def test_detect_sahjhan_command(self):
        """Detects sahjhan commands."""
        from _protocol_cache import is_sahjhan_cmd
        assert is_sahjhan_cmd("./bin/sahjhan status")
        assert is_sahjhan_cmd("./bin/sahjhan transition fix_commit")
        assert is_sahjhan_cmd("sahjhan status")
        assert is_sahjhan_cmd("sahjhan status && sahjhan transition fix_commit")
        assert not is_sahjhan_cmd("git commit -m 'sahjhan'")
        assert not is_sahjhan_cmd("echo sahjhan")
        # BH-016: chained commands with non-sahjhan segments must return False
        assert not is_sahjhan_cmd("git commit -m 'fix'; sahjhan status")
        assert not is_sahjhan_cmd("sahjhan status; git push")
        assert not is_sahjhan_cmd("git commit && sahjhan transition fix_commit")

    def test_contains_sahjhan_command(self):
        """#70 item 1: detect a sahjhan segment even when wrapped in a larger line.

        contains_sahjhan_cmd is the looser sibling of is_sahjhan_cmd — it
        matches re-sync lines like ``cd repo && sahjhan status | head`` so the
        stall block (a nudge, not a security gate) can be cleared without
        stripping the shell wrapping.
        """
        from _protocol_cache import contains_sahjhan_cmd
        # The exact repro from #70 item 1 — previously stayed blocked.
        assert contains_sahjhan_cmd("cd repo && sahjhan status | head")
        assert contains_sahjhan_cmd("git commit -m 'fix'; sahjhan status")
        assert contains_sahjhan_cmd("sahjhan status")
        assert contains_sahjhan_cmd("cd /project && ./bin/sahjhan event test_failed_before_fix")
        # sahjhan appearing only as quoted data / prose is not an invocation.
        assert not contains_sahjhan_cmd("git commit -m 'sahjhan'")
        assert not contains_sahjhan_cmd("echo sahjhan")
        assert not contains_sahjhan_cmd("echo hello")

    def test_sahjhan_cmd_bare_binary_name(self):
        """BH-006 run 29: bare platform binary names must be detected."""
        from _protocol_cache import is_sahjhan_cmd
        assert is_sahjhan_cmd("sahjhan-aarch64-apple-darwin status")
        assert is_sahjhan_cmd("sahjhan-x86_64-unknown-linux-gnu transition run_start")

    @pytest.mark.parametrize("command", [
        "/tmp/sahjhan-test/run.sh", "bash /tmp/sahjhan-test/run.sh", "sahjhandler status",
    ])
    def test_a_path_through_a_directory_named_like_the_engine_is_not_it(self, command):
        """The commit gate lets every sahjhan command through."""
        from _protocol_cache import contains_sahjhan_cmd, is_sahjhan_cmd
        assert not is_sahjhan_cmd(command)
        assert not contains_sahjhan_cmd(f"cd repo && {command}")

    def test_sahjhan_cmd_with_redirect(self):
        """Issue #29 R1: 2>&1 must not break sahjhan detection."""
        from _protocol_cache import is_sahjhan_cmd
        assert is_sahjhan_cmd("sahjhan status 2>&1")
        assert is_sahjhan_cmd("./bin/sahjhan-aarch64-apple-darwin status 2>&1")
        assert is_sahjhan_cmd("sahjhan status 2>&1 && sahjhan transition fix_commit 2>&1")
        # Non-sahjhan with redirect still false
        assert not is_sahjhan_cmd("git status 2>&1")

    def test_sahjhan_cmd_with_export_prefix(self):
        """Issue #29 R2: export/env prefix must not break sahjhan detection."""
        from _protocol_cache import is_sahjhan_cmd
        assert is_sahjhan_cmd("export PATH=/usr/bin:$PATH && sahjhan status")
        assert is_sahjhan_cmd("PATH=/foo:$PATH sahjhan status")
        assert is_sahjhan_cmd("export FOO=bar && sahjhan status && sahjhan transition fix_commit")
        # Mixed with non-sahjhan still false
        assert not is_sahjhan_cmd("export PATH=/usr/bin:$PATH && git commit -m 'fix'")

    def test_sahjhan_cmd_with_multiple_env_vars(self):
        """Multiple inline env vars are correctly stripped before sahjhan detection.

        _split_shell_segments strips ALL leading env var assignments (regex uses +):
        FOO=bar BAZ=1 sahjhan status → strips both → leaves 'sahjhan status'
        → parts[0] = 'sahjhan' → recognized → returns True.
        """
        from _protocol_cache import is_sahjhan_cmd
        assert is_sahjhan_cmd("FOO=bar BAZ=1 sahjhan status"), (
            "Multiple env var prefixes broke sahjhan detection"
        )

    def test_split_shell_segments_strips_multiple_env_vars(self):
        """_split_shell_segments must strip all leading env var assignments."""
        from _protocol_cache import _split_shell_segments
        segments = _split_shell_segments("A=1 B=2 C=3 sahjhan status")
        assert len(segments) == 1
        # After stripping all env vars, should be just "sahjhan status"
        assert segments[0].startswith("sahjhan"), (
            f"Expected 'sahjhan ...' after stripping env vars, got: {segments[0]!r}"
        )

    def test_git_commit_with_redirect(self):
        """Issue #29 R1: 2>&1 must not break git commit detection."""
        from _protocol_cache import is_git_commit
        assert is_git_commit("git commit -m 'fix: stuff' 2>&1")
        assert is_git_commit("git add . && git commit -m 'feat: x' 2>&1")
        # Amend with redirect still correctly rejected
        assert not is_git_commit("git commit --amend 2>&1")

    def test_compute_obligations_no_cache(self):
        """No obligations when no cache."""
        from _protocol_cache import compute_obligations
        assert compute_obligations(None) == []

    def test_compute_obligations_unregistered_commits(self):
        """Unregistered commits produce obligation."""
        from _protocol_cache import compute_obligations, empty_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["unregistered_commits"] = ["abc", "def"]
        obligations = compute_obligations(cache)
        assert any("fix_commit" in o["msg"] for o in obligations)
        assert any(o["blocks_commit"] for o in obligations)

    def test_compute_obligations_pattern_check_due(self):
        """Pattern check due after 3+ fixes."""
        from _protocol_cache import compute_obligations, empty_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["pattern_analysis_overdue"] = True
        obligations = compute_obligations(cache)
        assert any("pattern_check" in o["msg"] for o in obligations)

    def test_compute_obligations_stall(self):
        """Stall detected after threshold."""
        from _protocol_cache import compute_obligations, empty_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["stall"] = 16
        obligations = compute_obligations(cache)
        assert any(o["blocks_all"] for o in obligations)

    def test_format_injection_under_30_tokens(self):
        """Injected text must be under 30 tokens."""
        from _protocol_cache import compute_obligations, empty_cache, format_injection
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["unregistered_commits"] = ["a", "b", "c"]
        cache["perspective"] = "component"
        cache["perspectives_done"] = 2
        cache["perspectives_total"] = 13
        cache["pattern_analysis_overdue"] = True
        obligations = compute_obligations(cache)
        text = format_injection(obligations, cache)
        # Rough token estimate: words + punctuation
        token_estimate = len(text.split())
        assert token_estimate <= 35, f"Injection too verbose ({token_estimate} tokens): {text}"


class TestParseStatusText:
    """Tests for parse_status_text — parses sahjhan status output."""

    def test_parses_available_transitions(self):
        """BH-013: Available transitions are correctly parsed from sahjhan output."""
        from _protocol_cache import parse_status_text

        text = (
            "state: fix_loop (51 events, chain valid)\n"
            "sets:\n"
            "  perspective: 0/13 [· component, · integration]\n"
            "next:\n"
            "  resume: ready\n"
            "    ✓ 'context_reset' event exists since last transition\n"
            "  fix_commit: ready\n"
            "    ✓ cache state matches\n"
            "  converge: blocked\n"
            "    ✗ not all perspectives complete\n"
        )
        result = parse_status_text(text)
        assert "resume" in result["available_transitions"]
        assert "fix_commit" in result["available_transitions"]
        assert "converge" not in result["available_transitions"]

    def test_parses_state_and_event_count(self):
        """Basic parsing of state line."""
        from _protocol_cache import parse_status_text

        text = "state: awaiting_clear (25 events, chain valid)\n"
        result = parse_status_text(text)
        assert result["current_state"] == "awaiting_clear"
        assert result["event_count"] == 25

    def test_parses_perspective_sets(self):
        """Parses perspective completion from sets output."""
        from _protocol_cache import parse_status_text

        text = (
            "state: fix_loop (30 events, chain valid)\n"
            "sets:\n"
            "  perspective: 5/13 [✓ component, ✓ integration, · security]\n"
        )
        result = parse_status_text(text)
        assert result["sets"]["perspective"]["complete"] == 5
        assert result["sets"]["perspective"]["total"] == 13
        assert result["perspectives_done"] == 5

    def test_current_perspective_first_incomplete(self):
        """BH-018: current_perspective should be the first non-✓ member."""
        from _protocol_cache import parse_status_text

        text = (
            "state: fix_loop (30 events, chain valid)\n"
            "sets:\n"
            "  perspective: 2/13 [✓ component, ✓ integration, security, error-propagation]\n"
        )
        result = parse_status_text(text)
        assert result["current_perspective"] == "security"

    def test_current_perspective_all_complete(self):
        """BH-018: When all perspectives have ✓, current_perspective is 'all_complete'."""
        from _protocol_cache import parse_status_text

        text = (
            "state: fix_loop (80 events, chain valid)\n"
            "sets:\n"
            "  perspective: 13/13 [✓ component, ✓ integration, ✓ security]\n"
        )
        result = parse_status_text(text)
        assert result["current_perspective"] == "all_complete"

    def test_current_perspective_no_set_data(self):
        """BH-018: Without perspective set data, current_perspective stays unknown."""
        from _protocol_cache import parse_status_text

        text = "state: idle (0 events, chain valid)\n"
        result = parse_status_text(text)
        assert result["current_perspective"] == "unknown"

    def test_parse_status_text_ledger_line(self):
        """parse_status_text extracts run_number from Ledger line (sahjhan v0.11.0+)."""
        from _protocol_cache import parse_status_text

        text = (
            "Ledger: run-31 (active-ledger marker)\n"
            "state: fix_loop (59 events, chain valid)\n"
        )
        result = parse_status_text(text)
        assert result["run_number"] == "31"
        assert result["ledger_name"] == "run-31"
        assert result["ledger_source"] == "active-ledger marker"

    def test_parse_status_text_ledger_line_default(self):
        """parse_status_text handles default ledger (no run number)."""
        from _protocol_cache import parse_status_text

        text = (
            "Ledger: default (no active-ledger marker)\n"
            "state: idle (0 events, chain valid)\n"
        )
        result = parse_status_text(text)
        assert result["run_number"] == "0"
        assert result["ledger_name"] == "default"

    def test_parse_status_text_ledger_line_explicit(self):
        """parse_status_text handles explicit --ledger flag."""
        from _protocol_cache import parse_status_text

        text = (
            "Ledger: project (explicit --ledger flag)\n"
            "state: idle (5 events, chain valid)\n"
        )
        result = parse_status_text(text)
        assert result["ledger_name"] == "project"
        assert result["run_number"] == "0"


class TestRunsTransition:
    """#77: _runs_transition distinguishes the mutating `transition <cmd>` verb
    from read-only diagnostics that only mention the command name as a token.
    This is what stops a diagnostic from silently moving cache bookkeeping."""

    def test_bare_transition_matches(self):
        from protocol_tracker import _runs_transition
        assert _runs_transition("sahjhan transition fix_commit BH-001", "fix_commit")

    def test_transition_with_config_dir_matches(self):
        from protocol_tracker import _runs_transition
        assert _runs_transition(
            "sahjhan --config-dir /x/y transition fix_commit BH-001", "fix_commit"
        )

    def test_pattern_check_transition_matches(self):
        from protocol_tracker import _runs_transition
        assert _runs_transition("sahjhan transition pattern_check", "pattern_check")

    def test_gate_check_diagnostic_does_not_match(self):
        from protocol_tracker import _runs_transition
        assert not _runs_transition("sahjhan gate check fix_commit", "fix_commit")
        assert not _runs_transition("sahjhan gate check pattern_check", "pattern_check")

    def test_query_mentioning_token_does_not_match(self):
        from protocol_tracker import _runs_transition
        assert not _runs_transition(
            "sahjhan query \"SELECT * FROM events WHERE command='fix_commit'\"",
            "fix_commit",
        )

    def test_flag_value_does_not_match(self):
        from protocol_tracker import _runs_transition
        assert not _runs_transition("sahjhan status --ledger fix_commit-test", "fix_commit")

    def test_trailing_transition_token_is_safe(self):
        """`transition` as the final token must not index past the end."""
        from protocol_tracker import _runs_transition
        assert not _runs_transition("sahjhan transition", "fix_commit")


class TestStallCounterIsPerActor:
    """P3.2: the stall counter is a charge against one actor's own commands.

    Run-global, it made 54 distinct actors drive one number — 112 of 114
    denials fired at exactly stall=16, and a subagent could be blocked by
    traffic it never generated or freed by a sibling it never spoke to.
    Claude Code stamps `agent_id` on a hook event fired inside a subagent and
    omits it on the main thread, so the orchestrator is the empty-string
    actor. These run the hooks as subprocesses because that is the interface
    Claude Code actually uses (CLAUDE.md's subagent-parity rule).
    """

    def _fix_loop_cache(self, tmp_path, stall=None):
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        if stall is not None:
            cache["stall"] = stall
        write_cache(str(tmp_path), cache)
        return cache

    def _run(self, tmp_path, command, agent_id=None, hook="protocol_tracker.py"):
        event = {
            "tool_name": "Bash",
            "tool_input": {"command": command},
            "tool_response": {"exit_code": 0, "output": ""},
            "cwd": str(tmp_path),
        }
        if agent_id is not None:
            event["agent_id"] = agent_id
        return run_enforcement_hook(hook, event)

    def test_a_subagents_command_does_not_charge_the_orchestrator(self, tmp_path, mock_daemon):
        from _protocol_cache import ORCHESTRATOR, read_cache, stall_count
        self._fix_loop_cache(tmp_path)

        self._run(tmp_path, "echo hello", agent_id="sub_abc123")

        cache = read_cache(str(tmp_path))
        assert stall_count(cache, "sub_abc123") == 1
        assert stall_count(cache, ORCHESTRATOR) == 0

    def test_two_subagents_do_not_share_a_count(self, tmp_path, mock_daemon):
        """The 54-actors bug: one number charged for everybody's work."""
        from _protocol_cache import read_cache, stall_count
        self._fix_loop_cache(tmp_path)

        for _ in range(3):
            self._run(tmp_path, "echo a", agent_id="sub_a")
        self._run(tmp_path, "echo b", agent_id="sub_b")

        cache = read_cache(str(tmp_path))
        assert stall_count(cache, "sub_a") == 3
        assert stall_count(cache, "sub_b") == 1

    def test_a_siblings_resync_does_not_clear_another_actors_stall(self, tmp_path, mock_daemon):
        """A protocol event is evidence about its emitter and nobody else."""
        from _protocol_cache import read_cache, stall_count
        self._fix_loop_cache(tmp_path, stall={"sub_a": 12, "sub_b": 2})
        _force_no_binary(tmp_path)

        self._run(tmp_path, "sahjhan status", agent_id="sub_b")

        cache = read_cache(str(tmp_path))
        assert stall_count(cache, "sub_a") == 12
        assert stall_count(cache, "sub_b") == 0

    def test_the_gate_blocks_the_stalled_actor_and_not_its_sibling(self, tmp_path, mock_daemon):
        self._fix_loop_cache(tmp_path, stall={"sub_a": 20})

        _, blocked, _ = self._run(
            tmp_path, "echo work", agent_id="sub_a", hook="commit_gate.py",
        )
        _, allowed, _ = self._run(
            tmp_path, "echo work", agent_id="sub_b", hook="commit_gate.py",
        )

        assert blocked.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"
        assert allowed.get("hookSpecificOutput", {}).get("permissionDecision") != "deny"

    def test_the_orchestrator_is_an_actor_not_a_wildcard(self, tmp_path, mock_daemon):
        """A main-thread call carries no agent_id and must not read a subagent's count."""
        self._fix_loop_cache(tmp_path, stall={"sub_a": 20})

        _, out, _ = self._run(tmp_path, "echo work", hook="commit_gate.py")

        assert out.get("hookSpecificOutput", {}).get("permissionDecision") != "deny"

    def test_a_cache_written_before_keying_counts_as_the_orchestrators(self, tmp_path, mock_daemon):
        """Upgrading mid-run must not hand a stalled orchestrator a free reset."""
        self._fix_loop_cache(tmp_path, stall=20)

        _, out, _ = self._run(tmp_path, "echo work", hook="commit_gate.py")

        assert out.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"


class TestPatternDoneClearsOverdue:
    """P3.4: the cached `pattern_analysis_overdue` flag must not survive the
    transition that discharges it.

    The flag is derived from the ledger, never mirrored — but the derivation
    runs behind a 5s subprocess that returns None on failure, and None means
    "keep the last value". So a query that cannot run preserves a stale True
    and the run is told a round is due immediately after finishing one. The
    clear below is the only write that moves this flag without asking the
    ledger, and it moves it in the releasing direction only: nothing that
    raises the flag is bypassed, so the two can never disagree in the
    direction that blocks.
    """

    def test_pattern_done_clears_the_flag_without_the_ledger(self, tmp_path, mock_daemon):
        """The clear survives a derivation that could not run."""
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["pattern_analysis_overdue"] = True
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)
        _force_no_binary(tmp_path)

        run_enforcement_hook("protocol_tracker.py", {
            "tool_name": "Bash",
            "tool_input": {"command": "sahjhan transition pattern_done"},
            "tool_response": {"exit_code": 0, "output": "Transition: pattern_analysis -> fix_loop"},
            "cwd": str(tmp_path),
        })

        assert read_cache(str(tmp_path))["pattern_analysis_overdue"] is False

    def test_diagnostic_naming_pattern_done_does_not_clear(self, tmp_path, mock_daemon):
        """Reading about the transition is not running it."""
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["pattern_analysis_overdue"] = True
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)
        _force_no_binary(tmp_path)

        run_enforcement_hook("protocol_tracker.py", {
            "tool_name": "Bash",
            "tool_input": {"command": "sahjhan gate check pattern_done"},
            "tool_response": {"exit_code": 0, "output": "not ready"},
            "cwd": str(tmp_path),
        })

        assert read_cache(str(tmp_path))["pattern_analysis_overdue"] is True

    def test_a_refused_pattern_done_clears_nothing(self, tmp_path, mock_daemon):
        """The round is discharged by the transition landing, not by trying it.

        Same shape as the pending-commit clear one branch below, and the same
        answer: `_runs_transition` reads the command, `exit_code` reads the
        engine, and only the engine knows whether the round actually closed.
        A refused `pattern_done` leaves the round owed.
        """
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["pattern_analysis_overdue"] = True
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)
        _force_no_binary(tmp_path)

        run_enforcement_hook("protocol_tracker.py", {
            "tool_name": "Bash",
            "tool_input": {"command": "sahjhan transition pattern_done"},
            "tool_response": {"exit_code": 1, "output": "gate not satisfied"},
            "cwd": str(tmp_path),
        })

        assert read_cache(str(tmp_path))["pattern_analysis_overdue"] is True


class TestProtocolTracker:
    """Tests for protocol_tracker.py PostToolUse hook."""

    def test_allows_all_commands(self):
        """Tracker never blocks — it's observation only."""
        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "ls -la"},
            "tool_response": {"exit_code": 0, "output": ""},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("protocol_tracker.py", event)
        assert code == 0
        assert output.get("continue") is True

    def test_detects_git_commit(self, tmp_path, mock_daemon):
        """Git commit updates cache with unregistered commit."""
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "git commit -m 'fix: stuff'"},
            "tool_response": {"exit_code": 0, "output": "[dev abc1234] fix: stuff"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("protocol_tracker.py", event)
        assert code == 0

        updated = read_cache(str(tmp_path))
        assert updated is not None
        # Keyed by actor since P0.3/D41; no `agent_id` means the orchestrator.
        assert updated["unregistered_commits"] == {"": ["abc1234"]}

    def test_detects_git_commit_cc2x_payload(self, tmp_path, mock_daemon):
        """CC 2.x Bash payload registers commits (#75).

        On Claude Code 2.x the Bash tool_response carries stdout under
        ``stdout`` and has no ``exit_code`` (PostToolUse fires only on
        success). The old ``.output`` / ``.exit_code == 0`` read saw an empty
        string and a ``-1`` sentinel, so the git-commit branch never fired and
        commits went unregistered. The shape-tolerant read fixes it.
        """
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "git commit -m 'fix: stuff'"},
            "tool_response": {
                "stdout": "[dev abc1234] fix: stuff",
                "stderr": "",
                "interrupted": False,
                "isImage": False,
                "noOutputExpected": False,
            },
            "cwd": str(tmp_path),
        }
        code, _output, _ = run_enforcement_hook("protocol_tracker.py", event)
        assert code == 0

        updated = read_cache(str(tmp_path))
        assert updated is not None
        # Keyed by actor since P0.3/D41; no `agent_id` means the orchestrator.
        assert updated["unregistered_commits"] == {"": ["abc1234"]}

    def test_increments_stall_counter(self, tmp_path, mock_daemon):
        """Commands that can change the tree increment stall.

        Read-only inspection is exempt alongside TDD commands — see
        ``TestReadOnlyCommandsDoNotStall`` in test_hook_chains.py — so the
        example here has to be something that actually writes.
        """
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, read_cache, stall_count, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["stall"] = 5
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "touch some_file.py"},
            "tool_response": {"exit_code": 0, "output": ""},
            "cwd": str(tmp_path),
        }
        run_enforcement_hook("protocol_tracker.py", event)

        updated = read_cache(str(tmp_path))
        assert stall_count(updated) == 6

    def test_tdd_commands_skip_stall(self, tmp_path, mock_daemon):
        """Test/lint/type-check commands do not increment stall (BH-012)."""
        from _protocol_cache import empty_cache, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["stall"] = 3
        write_cache(str(tmp_path), cache)

        for cmd in ["python -m pytest --tb=short -q", "ruff check .", "mypy src/"]:
            event = {
                "tool_name": "Bash",
                "tool_input": {"command": cmd},
                "tool_response": {"exit_code": 0, "output": "ok"},
                "cwd": str(tmp_path),
            }
            run_enforcement_hook("protocol_tracker.py", event)

        updated = read_cache(str(tmp_path))
        assert updated["stall"] == 3, "TDD commands should not increment stall"

    def test_ignores_non_bash(self):
        """Non-Bash tool calls are ignored."""
        event = {"tool_name": "Read", "cwd": REPO_ROOT}
        code, output, _ = run_enforcement_hook("protocol_tracker.py", event)
        assert code == 0
        assert output.get("continue") is True

    def test_ignores_failed_git_commit(self, tmp_path, mock_daemon):
        """Failed git commit does not add to unregistered."""
        from _protocol_cache import empty_cache, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        write_cache(str(tmp_path), cache)

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "git commit -m 'fix: stuff'"},
            "tool_response": {"exit_code": 1, "output": "nothing to commit"},
            "cwd": str(tmp_path),
        }
        run_enforcement_hook("protocol_tracker.py", event)

        updated = read_cache(str(tmp_path))
        assert updated["unregistered_commits"] == {}

    def test_no_cache_no_update(self):
        """Without existing cache, non-sahjhan commands are no-ops."""
        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "ls"},
            "tool_response": {"exit_code": 0, "output": ""},
            "cwd": "/tmp/nonexistent",
        }
        code, output, _ = run_enforcement_hook("protocol_tracker.py", event)
        assert code == 0

    def test_sahjhan_cmd_updates_last_sahjhan_cmd(self, tmp_path, mock_daemon):
        """Sahjhan commands update last_sahjhan_cmd timestamp."""
        from _protocol_cache import empty_cache, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        write_cache(str(tmp_path), cache)

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "sahjhan status"},
            "tool_response": {"exit_code": 0, "output": "state: fix_loop (10 events, chain valid)"},
            "cwd": str(tmp_path),
        }
        run_enforcement_hook("protocol_tracker.py", event)

        updated = read_cache(str(tmp_path))
        assert updated is not None
        assert updated.get("last_sahjhan_cmd"), "last_sahjhan_cmd should be set"
        from datetime import datetime
        datetime.fromisoformat(updated["last_sahjhan_cmd"])

    def test_non_sahjhan_cmd_does_not_update_last_sahjhan_cmd(self, tmp_path, mock_daemon):
        """Regular bash commands do NOT update last_sahjhan_cmd."""
        from _protocol_cache import empty_cache, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = "2026-01-01T00:00:00+00:00"
        write_cache(str(tmp_path), cache)

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "ls -la"},
            "tool_response": {"exit_code": 0, "output": "total 0"},
            "cwd": str(tmp_path),
        }
        run_enforcement_hook("protocol_tracker.py", event)

        updated = read_cache(str(tmp_path))
        assert updated["last_sahjhan_cmd"] == "2026-01-01T00:00:00+00:00"

    def test_git_commit_does_not_update_last_sahjhan_cmd(self, tmp_path, mock_daemon):
        """Git commits do NOT update last_sahjhan_cmd."""
        from _protocol_cache import empty_cache, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = "2026-01-01T00:00:00+00:00"
        write_cache(str(tmp_path), cache)

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "git commit -m 'fix: stuff'"},
            "tool_response": {"exit_code": 0, "output": "[dev abc1234] fix: stuff"},
            "cwd": str(tmp_path),
        }
        run_enforcement_hook("protocol_tracker.py", event)

        updated = read_cache(str(tmp_path))
        assert updated["last_sahjhan_cmd"] == "2026-01-01T00:00:00+00:00"

    def test_stale_enforcement_skips_stall(self, tmp_path, mock_daemon):
        """When enforcement is stale, protocol_tracker does not increment stall.

        The command has to be one that *would* tick, or staleness is not
        what the assertion is measuring.
        """
        from _protocol_cache import empty_cache, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["stall"] = 5
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"  # very stale
        write_cache(str(tmp_path), cache)

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "touch some_file.py"},
            "tool_response": {"exit_code": 0, "output": ""},
            "cwd": str(tmp_path),
        }
        run_enforcement_hook("protocol_tracker.py", event)

        updated = read_cache(str(tmp_path))
        assert updated["stall"] == 5, "Stall should not increment when enforcement is stale"

    def test_stale_enforcement_still_allows_sahjhan(self, tmp_path, mock_daemon):
        """Even with stale enforcement, sahjhan commands reactivate tracking."""
        from _protocol_cache import empty_cache, is_enforcement_fresh, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"  # very stale
        write_cache(str(tmp_path), cache)

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "sahjhan status"},
            "tool_response": {"exit_code": 0, "output": "state: fix_loop (10 events, chain valid)"},
            "cwd": str(tmp_path),
        }
        run_enforcement_hook("protocol_tracker.py", event)

        updated = read_cache(str(tmp_path))
        assert is_enforcement_fresh(updated), "Sahjhan command should reactivate freshness"

    @staticmethod
    def _track(tmp_path, command, *, minutes_idle, output=""):
        """Run the tracker on one Bash line, ``minutes_idle`` after the last sahjhan command.

        Returns the stamp the cache held before the line, and the cache after it.
        """
        from datetime import datetime, timedelta, timezone

        from _protocol_cache import empty_cache, read_cache, write_cache
        stamp = (datetime.now(timezone.utc) - timedelta(minutes=minutes_idle)).isoformat()  # noqa: UP017
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = stamp
        write_cache(str(tmp_path), cache)
        code, _output, _ = run_enforcement_hook("protocol_tracker.py", {
            "tool_name": "Bash",
            "tool_input": {"command": command},
            "tool_response": {"exit_code": 0, "output": output},
            "cwd": str(tmp_path),
        })
        assert code == 0
        return stamp, read_cache(str(tmp_path))

    @pytest.mark.parametrize("command", [
        "cd /project && sahjhan --config-dir /p/enforcement transition resume",
        "sahjhan --config-dir /p/enforcement transition resume | tail -5",
        "/p/bin/sahjhan --config-dir /p/enforcement status 2>&1 | head; cat notes.md",
    ])
    def test_a_stale_cache_compound_line_refreshes(self, tmp_path, mock_daemon, command):
        """A resume typed inside a longer line turns enforcement back on."""
        from _protocol_cache import is_enforcement_fresh
        _stamp, updated = self._track(tmp_path, command, minutes_idle=600)
        assert is_enforcement_fresh(updated), updated

    def test_a_stale_cache_line_that_only_prints_sahjhan_stays_stale(self, tmp_path, mock_daemon):
        """Naming sahjhan is not running it."""
        stamp, updated = self._track(
            tmp_path, "cd /project && echo run sahjhan status", minutes_idle=600,
        )
        assert updated["last_sahjhan_cmd"] == stamp

    @pytest.mark.parametrize("minutes_idle", [600, 10], ids=["stale", "fresh"])
    def test_a_commit_and_a_sahjhan_command_in_one_line_both_count(
        self, tmp_path, mock_daemon, minutes_idle
    ):
        """The commit is charged and the cache is stamped, whatever its age."""
        stamp, updated = self._track(
            tmp_path, "git commit -m 'fix: stuff' && sahjhan status",
            minutes_idle=minutes_idle,
            output="[dev abc1234] fix: stuff\nstate: fix_loop (10 events, chain valid)",
        )
        assert updated["unregistered_commits"] == {"": ["abc1234"]}
        assert updated["last_sahjhan_cmd"] > stamp

    @pytest.mark.parametrize("minutes_idle", [600, 10], ids=["stale", "fresh"])
    def test_a_commit_registered_in_its_own_line_is_not_left_charged(
        self, tmp_path, mock_daemon, minutes_idle
    ):
        """`fix_commit` runs after the commit it registers, so it discharges it."""
        stamp, updated = self._track(
            tmp_path,
            "git commit -m 'fix: BH-001' && sahjhan transition fix_commit BH-001",
            minutes_idle=minutes_idle, output="[dev abc1234] fix: BH-001",
        )
        assert updated["unregistered_commits"] == {}, updated
        assert updated["last_sahjhan_cmd"] > stamp


class TestCommitGate:
    """Tests for commit_gate.py PreToolUse hook."""

    def test_allows_when_no_cache(self):
        """No enforcement when no cache file exists."""
        event = {
            "tool_input": {"command": "git commit -m 'feat: new'"},
            "cwd": "/nonexistent/path",
        }
        code, output, _ = run_enforcement_hook("commit_gate.py", event)
        assert code == 0
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "allow"

    def test_blocks_commit_with_unregistered(self, tmp_path, mock_daemon):
        """Blocks git commit when prior commits unregistered."""
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["unregistered_commits"] = ["abc1234"]
        cache["perspective"] = "component"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        event = {
            "tool_input": {"command": "git commit -m 'fix: next'"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("commit_gate.py", event)
        assert code == 0
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "deny"
        reason = output.get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
        assert "unregistered" in reason.lower() or "fix_commit" in reason.lower()

    def test_allows_sahjhan_with_unregistered(self, tmp_path, mock_daemon):
        """Sahjhan commands always allowed, even with obligations."""
        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["unregistered_commits"] = ["abc1234"]
        write_cache(str(tmp_path), cache)

        event = {
            "tool_input": {"command": "./bin/sahjhan fix_commit --item-id BH-001"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("commit_gate.py", event)
        assert code == 0
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "allow"

    def test_allows_pytest_with_unregistered(self, tmp_path, mock_daemon):
        """Test commands allowed even with unregistered commits."""
        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["unregistered_commits"] = ["abc1234"]
        write_cache(str(tmp_path), cache)

        event = {
            "tool_input": {"command": "python -m pytest --tb=short -q"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("commit_gate.py", event)
        assert code == 0
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "allow"

    def test_blocks_on_stall(self, tmp_path, mock_daemon):
        """Blocks all non-sahjhan Bash after stall threshold."""
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["stall"] = 16
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        event = {
            "tool_input": {"command": "python -m pytest --tb=short -q"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("commit_gate.py", event)
        assert code == 0
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "deny"

    def test_pattern_overdue_advises_the_commit_instead_of_blocking_it(
        self, tmp_path, mock_daemon,
    ):
        """The round is owed at `iteration_boundary` and `set complete
        perspective`, not between a verified fix and its own commit. See
        tests/test_pattern_analysis_boundary.py."""
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["pattern_analysis_overdue"] = True
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        event = {
            "tool_input": {"command": "git commit -m 'fix: next'"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("commit_gate.py", event)
        assert code == 0
        payload = output.get("hookSpecificOutput", {})
        assert payload.get("permissionDecision") == "allow"
        assert "pattern_check" in payload.get("additionalContext", "")

    def test_injects_soft_obligation_non_commit_cmd(self, tmp_path, mock_daemon):
        """Pattern check due: non-commit commands still get soft injection (not blocked)."""
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["pattern_analysis_overdue"] = True
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        event = {
            "tool_input": {"command": "ls -la"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("commit_gate.py", event)
        assert code == 0
        # Non-commit commands should get soft injection, not blocked
        assert output.get("hookSpecificOutput", {}).get("permissionDecision") == "allow"
        context = output.get("hookSpecificOutput", {}).get("additionalContext", "")
        assert "pattern_check" in context.lower()

    def test_allows_sahjhan_when_pattern_overdue(self, tmp_path, mock_daemon):
        """Sahjhan commands allowed even when pattern analysis is overdue."""
        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["pattern_analysis_overdue"] = True
        write_cache(str(tmp_path), cache)

        event = {
            "tool_input": {"command": "./bin/sahjhan transition pattern_check"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("commit_gate.py", event)
        assert code == 0
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "allow"


class TestPrimerStateLine:
    """Tests for primer.py enforcement cache integration."""

    def test_primer_imports_format_state_line(self):
        """primer.py exposes format_state_line through its import chain."""
        import importlib
        sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
        try:
            importlib.import_module("primer")
            # Verify the module loaded successfully and has access to
            # format_state_line via its _protocol_cache import
            from _protocol_cache import format_state_line
            assert callable(format_state_line)
        finally:
            sys.path.pop(0)

    def test_format_state_line_output(self):
        """State line is terse and under 25 words."""
        from _protocol_cache import empty_cache, format_state_line
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["perspective"] = "component"
        cache["perspectives_done"] = 2
        cache["perspectives_total"] = 13
        cache["unregistered_commits"] = ["abc"]
        cache["pattern_analysis_overdue"] = True
        line = format_state_line(cache)
        assert line
        assert len(line.split()) <= 25, f"State line too long: {line}"
        assert "fix_loop" in line
        assert "component" in line

    def test_format_state_line_inactive(self):
        """No output when no active cache."""
        from _protocol_cache import format_state_line
        assert format_state_line(None) == ""


class TestEnforcementIntegration:
    """End-to-end: simulate a fix loop and verify enforcement."""

    def test_commit_blocked_after_unregistered(self, tmp_path, mock_daemon):
        """Full flow: tracker detects commit, gate blocks next commit."""
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, write_cache

        # Seed cache as if we're in an active fix loop
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["perspective"] = "component"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        # Simulate: git commit succeeds (tracker fires)
        tracker_event = {
            "tool_name": "Bash",
            "tool_input": {"command": "git commit -m 'fix(x): first'"},
            "tool_response": {"exit_code": 0, "output": "[dev aaa1111] fix(x): first"},
            "cwd": str(tmp_path),
        }
        run_enforcement_hook("protocol_tracker.py", tracker_event)

        # Now: git commit attempted (gate fires)
        gate_event = {
            "tool_input": {"command": "git commit -m 'fix(y): second'"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("commit_gate.py", gate_event)
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "deny", "Gate should block second commit"

        # But: sahjhan command is allowed
        sahjhan_event = {
            "tool_input": {"command": "./bin/sahjhan transition fix_commit --item-id BH-001"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("commit_gate.py", sahjhan_event)
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "allow", "Gate should allow sahjhan commands"

    def test_stall_blocks_all(self, tmp_path, mock_daemon):
        """Stall counter blocks everything except sahjhan."""
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, write_cache

        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["stall"] = 16
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        # Regular command blocked
        event = {
            "tool_input": {"command": "ls -la"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("commit_gate.py", event)
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "deny"

        # Sahjhan allowed
        event["tool_input"]["command"] = "./bin/sahjhan status"
        code, output, _ = run_enforcement_hook("commit_gate.py", event)
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "allow"

    def test_tracker_then_gate_full_cycle(self, tmp_path, mock_daemon):
        """Full cycle: commit -> blocked -> sahjhan fix_commit -> tracker clears -> allowed."""
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, read_cache, write_cache

        # Start with active fix loop
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["perspective"] = "component"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        # 1. Git commit (tracker records it)
        run_enforcement_hook("protocol_tracker.py", {
            "tool_name": "Bash",
            "tool_input": {"command": "git commit -m 'fix: first'"},
            "tool_response": {"exit_code": 0, "output": "[dev bbb2222] fix: first"},
            "cwd": str(tmp_path),
        })

        # 2. Verify cache has unregistered commit
        c = read_cache(str(tmp_path))
        assert c["unregistered_commits"] == {"": ["bbb2222"]}

        # 3. Gate blocks next commit
        _, out, _ = run_enforcement_hook("commit_gate.py", {
            "tool_input": {"command": "git commit -m 'fix: second'"},
            "cwd": str(tmp_path),
        })
        assert out.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"

        # 4. Simulate sahjhan fix_commit (tracker clears unregistered)
        run_enforcement_hook("protocol_tracker.py", {
            "tool_name": "Bash",
            "tool_input": {"command": "./bin/sahjhan transition fix_commit --item-id BH-001"},
            "tool_response": {"exit_code": 0, "output": "Transition: fix_loop -> fix_loop"},
            "cwd": str(tmp_path),
        })

        # 5. Verify unregistered commits cleared
        c = read_cache(str(tmp_path))
        assert c["unregistered_commits"] == {}
        # #77/#82: pattern_analysis_overdue is derived by running the gate's
        # own named query against the ledger, no longer a token-incremented
        # mirror. With no real ledger behind the mock daemon the transition
        # can't raise it — the derived path is covered by the real_daemon test
        # in tests/test_e2e_audit_flow.py.
        assert c["pattern_analysis_overdue"] is False

        # 6. Gate allows next commit
        _, out, _ = run_enforcement_hook("commit_gate.py", {
            "tool_input": {"command": "git commit -m 'fix: second'"},
            "cwd": str(tmp_path),
        })
        perm = out.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "allow", f"Expected allow after fix_commit, got {perm}"

    def test_fix_commit_substring_not_triggered_by_option(self, tmp_path, mock_daemon):
        """BH-017: 'fix_commit' in a ledger name does not clear unregistered_commits."""
        from _protocol_cache import empty_cache, read_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["unregistered_commits"] = ["abc123"]
        write_cache(str(tmp_path), cache)

        # A sahjhan command that mentions fix_commit in an option, not as a subcommand
        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "sahjhan status --ledger fix_commit-test"},
            "tool_response": {"exit_code": 0, "output": "state: fix_loop"},
            "cwd": str(tmp_path),
        }
        run_enforcement_hook("protocol_tracker.py", event)

        updated = read_cache(str(tmp_path))
        assert updated is not None
        assert updated["unregistered_commits"] == ["abc123"], (
            "fix_commit as part of a flag value should not clear unregistered_commits"
        )


class TestEnforcementFreshness:
    """Tests for is_enforcement_fresh() — sahjhan activity freshness check."""

    def test_none_cache_is_not_fresh(self):
        from _protocol_cache import is_enforcement_fresh
        assert is_enforcement_fresh(None) is False

    def test_missing_field_is_not_fresh(self):
        from _protocol_cache import empty_cache, is_enforcement_fresh
        cache = empty_cache()
        assert is_enforcement_fresh(cache) is False

    def test_recent_timestamp_is_fresh(self):
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, is_enforcement_fresh
        cache = empty_cache()
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        assert is_enforcement_fresh(cache) is True

    def test_stale_timestamp_is_not_fresh(self):
        from datetime import datetime, timedelta, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, is_enforcement_fresh
        cache = empty_cache()
        cache["last_sahjhan_cmd"] = (
            datetime.now(timezone.utc) - timedelta(minutes=45)  # noqa: UP017
        ).isoformat()
        assert is_enforcement_fresh(cache) is False

    def test_exactly_at_threshold_is_fresh(self):
        from datetime import datetime, timedelta, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, is_enforcement_fresh
        cache = empty_cache()
        cache["last_sahjhan_cmd"] = (
            datetime.now(timezone.utc) - timedelta(minutes=29)  # noqa: UP017
        ).isoformat()
        assert is_enforcement_fresh(cache) is True

    def test_custom_threshold(self):
        from datetime import datetime, timedelta, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, is_enforcement_fresh
        cache = empty_cache()
        cache["last_sahjhan_cmd"] = (
            datetime.now(timezone.utc) - timedelta(minutes=10)  # noqa: UP017
        ).isoformat()
        assert is_enforcement_fresh(cache, threshold_minutes=5) is False
        assert is_enforcement_fresh(cache, threshold_minutes=15) is True

    def test_garbage_timestamp_is_not_fresh(self):
        from _protocol_cache import empty_cache, is_enforcement_fresh
        cache = empty_cache()
        cache["last_sahjhan_cmd"] = "not-a-timestamp"
        assert is_enforcement_fresh(cache) is False

    def test_empty_string_is_not_fresh(self):
        from _protocol_cache import empty_cache, is_enforcement_fresh
        cache = empty_cache()
        cache["last_sahjhan_cmd"] = ""
        assert is_enforcement_fresh(cache) is False


class TestStopHookFreshness:
    """Tests for stop_hook.py freshness-gated enforcement (issue #24)."""

    def test_allows_stop_when_no_sahjhan_dir(self):
        """No .sahjhan directory → allow stop immediately."""
        event = {"cwd": "/tmp/no-audit-here"}
        code, output, _ = run_enforcement_hook("stop_hook.py", event)
        assert code == 0
        assert output == {}  # no output = allow

    def test_blocks_stop_in_active_audit(self, tmp_path, mock_daemon):
        """Active audit (fresh enforcement, non-terminal state) → block."""
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)
        # Write a live daemon PID so liveness check doesn't short-circuit
        pid_file = tmp_path / "docs" / "holtz" / ".sahjhan" / "daemon-init-pid"
        pid_file.write_text(str(os.getpid()))

        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook("stop_hook.py", event)
        assert code == 0
        assert output.get("decision") == "block"
        assert "fix_loop" in output.get("reason", "")

    def test_warns_stop_in_stale_audit(self, tmp_path, mock_daemon):
        """Stale audit (old last_sahjhan_cmd, non-terminal state) → warn, allow."""
        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"  # very stale
        write_cache(str(tmp_path), cache)
        # Write a live daemon PID so liveness check doesn't short-circuit
        pid_file = tmp_path / "docs" / "holtz" / ".sahjhan" / "daemon-init-pid"
        pid_file.write_text(str(os.getpid()))

        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook("stop_hook.py", event)
        assert code == 0
        assert "systemMessage" in output
        msg = output.get("systemMessage", "").lower()
        assert "stale" in msg or "abandoned" in msg

    def test_allows_stop_in_terminal_state(self, tmp_path, mock_daemon):
        """Terminal state (finalized) → allow stop regardless of freshness."""
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "finalized"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook("stop_hook.py", event)
        assert code == 0
        assert output == {}  # no output = allow

    def test_allows_stop_in_idle_state(self, tmp_path, mock_daemon):
        """Idle state → allow stop regardless of freshness."""
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "idle"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook("stop_hook.py", event)
        assert code == 0
        assert output == {}

    def test_warns_when_no_cache_but_sahjhan_dir_exists(self, tmp_path):
        """Issue #48 bug 1: Has .sahjhan dir but no enforcement cache → warn (not block).

        Changed from block (issue #29 R5) to warn to prevent infinite loop
        when daemon is alive but cache is unreachable (macOS auth failure).
        """
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        # Write a live daemon PID so liveness check doesn't short-circuit
        (sahjhan_dir / "daemon-init-pid").write_text(str(os.getpid()))

        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook("stop_hook.py", event)
        assert code == 0
        # Was "block" (issue #29 R5), now warn with systemMessage (issue #48)
        assert "systemMessage" in output, (
            f"Missing both caches should warn, not block (issue #48 bug 1), got: {output}"
        )
        assert "decision" not in output, f"Warn should not have decision field, got: {output}"
        msg = output.get("systemMessage", "").lower()
        assert "unavailable" in msg or "status-cache" in msg, (
            f"Warn message should mention 'unavailable' or 'status-cache', got: {output.get('systemMessage')}"
        )

    def test_block_message_includes_state(self, tmp_path, mock_daemon):
        """Block message should include current state name."""
        from datetime import datetime, timezone  # noqa: UP017

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)
        # Write a live daemon PID so liveness check doesn't short-circuit
        pid_file = tmp_path / "docs" / "holtz" / ".sahjhan" / "daemon-init-pid"
        pid_file.write_text(str(os.getpid()))

        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook("stop_hook.py", event)
        assert output.get("decision") == "block"
        reason = output.get("reason", "")
        assert "fix_loop" in reason
        assert "not terminal" in reason.lower() or "complete" in reason.lower()

    def test_block_message_surfaces_daemon_file_state_mismatch(self, tmp_path, mock_daemon):
        """#57 signature: daemon says one state, status-cache.json another.

        The block message must surface the disagreement — the tqdm run
        needed ~150 blocked turns to diagnose it from message formats.
        """
        import json as _json
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "merge_ready"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        (sahjhan_dir / "daemon-init-pid").write_text(str(os.getpid()))
        (sahjhan_dir / "status-cache.json").write_text(
            _json.dumps({"current_state": "awaiting_clear"})
        )

        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook("stop_hook.py", event)
        assert output.get("decision") == "block"
        reason = output.get("reason", "")
        assert "merge_ready" in reason
        assert "awaiting_clear" in reason, (
            "block message must surface the daemon-vs-file state mismatch"
        )
        assert "0.14.0" in reason, "message should point at the binary fix version"

    def test_allows_stop_in_awaiting_clear_state(self, tmp_path, mock_daemon):
        """Issue #32: awaiting_clear is a stop-allowed state — agent must be able to stop."""
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "awaiting_clear"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook("stop_hook.py", event)
        assert code == 0
        assert output == {}  # no output = allow


class TestStopHookDaemonCleanup:
    """Tests for daemon cleanup in stop_hook.py."""

    def test_block_message_includes_manual_hint(self, tmp_path, mock_daemon):
        """Blocked stop message names holtz-stop, the user's way to end the audit."""
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)
        # Write a live daemon PID so liveness check doesn't short-circuit
        pid_file = tmp_path / "docs" / "holtz" / ".sahjhan" / "daemon-init-pid"
        pid_file.write_text(str(os.getpid()))

        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook("stop_hook.py", event)
        reason = output.get("reason", "")
        assert "holtz-stop" in reason, (
            f"Block message should name holtz-stop, got: {reason}"
        )


class TestStopHookDaemonCleanupGating:
    """Issue #43: awaiting_clear allows stop but must NOT kill daemon."""

    def test_awaiting_clear_does_not_kill_daemon(self, tmp_path, mock_daemon):
        """awaiting_clear: stop allowed, daemon NOT killed (key needed for resume)."""
        from datetime import datetime, timezone
        from unittest.mock import patch

        import pytest

        from _protocol_cache import empty_cache, write_cache

        cache = empty_cache()
        cache["state"] = "awaiting_clear"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        import stop_hook
        with (
            patch.object(stop_hook, "_try_stop_daemon") as mock_stop,
            patch.object(stop_hook, "read_event", return_value={"cwd": str(tmp_path)}),
            patch.object(stop_hook, "_has_active_audit", return_value=True),
        ):
            with pytest.raises(SystemExit) as exc_info:
                stop_hook.main()
            assert exc_info.value.code == 0
        mock_stop.assert_not_called()

    def test_finalized_still_kills_daemon(self, tmp_path, mock_daemon):
        """finalized: stop allowed AND daemon killed (no audit to resume)."""
        from datetime import datetime, timezone
        from unittest.mock import patch

        import pytest

        from _protocol_cache import empty_cache, write_cache

        cache = empty_cache()
        cache["state"] = "finalized"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        import stop_hook
        with (
            patch.object(stop_hook, "_try_stop_daemon") as mock_stop,
            patch.object(stop_hook, "read_event", return_value={"cwd": str(tmp_path)}),
            patch.object(stop_hook, "_has_active_audit", return_value=True),
            patch.object(stop_hook, "_read_init_pid", return_value=os.getpid()),
        ):
            with pytest.raises(SystemExit) as exc_info:
                stop_hook.main()
            assert exc_info.value.code == 0
        mock_stop.assert_called_once()

    def test_stale_awaiting_clear_takes_allowed_path_without_daemon_kill(self, tmp_path, mock_daemon):
        """Stale awaiting_clear hits _STOP_ALLOWED_STATES (not staleness path), daemon survives."""
        from unittest.mock import patch

        import pytest

        from _protocol_cache import empty_cache, write_cache

        cache = empty_cache()
        cache["state"] = "awaiting_clear"
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"  # very stale
        write_cache(str(tmp_path), cache)

        import stop_hook
        with (
            patch.object(stop_hook, "_try_stop_daemon") as mock_stop,
            patch.object(stop_hook, "read_event", return_value={"cwd": str(tmp_path)}),
            patch.object(stop_hook, "_has_active_audit", return_value=True),
        ):
            with pytest.raises(SystemExit) as exc_info:
                stop_hook.main()
            assert exc_info.value.code == 0
        mock_stop.assert_not_called()


class TestExitEnforcementError:
    """Tests for exit_enforcement_error() shared utility."""

    def test_blocks_pretooluse_during_active_fresh_audit(self, tmp_path, mock_daemon, capsys):
        """Active audit + fresh enforcement + PreToolUse → block with reason."""
        import json
        from datetime import datetime, timezone  # noqa: UP017

        import pytest

        from _common import exit_enforcement_error
        from _protocol_cache import empty_cache, write_cache

        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        with pytest.raises(SystemExit) as exc_info:
            exit_enforcement_error(str(tmp_path), "daemon unreachable", "PreToolUse")

        assert exc_info.value.code == 0
        output = json.loads(capsys.readouterr().out)
        reason = output["hookSpecificOutput"]["permissionDecisionReason"]
        assert "ENFORCEMENT DEGRADED" in reason
        assert "daemon unreachable" in reason

    def test_warns_posttooluse_during_active_fresh_audit(self, tmp_path, mock_daemon, capsys):
        """Active audit + fresh enforcement + PostToolUse → warn."""
        import json
        from datetime import datetime, timezone  # noqa: UP017

        import pytest

        from _common import exit_enforcement_error
        from _protocol_cache import empty_cache, write_cache

        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        with pytest.raises(SystemExit) as exc_info:
            exit_enforcement_error(str(tmp_path), "daemon unreachable", "PostToolUse")

        assert exc_info.value.code == 0
        output = json.loads(capsys.readouterr().out)
        hook_output = output.get("hookSpecificOutput", {})
        assert "ENFORCEMENT DEGRADED" in hook_output.get("additionalContext", "")

    def test_allows_when_no_active_audit(self, tmp_path, capsys):
        """No .sahjhan dir → allow (fail-open)."""
        import json

        import pytest

        from _common import exit_enforcement_error

        with pytest.raises(SystemExit) as exc_info:
            exit_enforcement_error(str(tmp_path), "daemon unreachable", "PreToolUse")

        assert exc_info.value.code == 0
        output = json.loads(capsys.readouterr().out)
        assert output.get("hookSpecificOutput", {}).get("permissionDecision") == "allow"

    def test_allows_when_stale_enforcement(self, tmp_path, mock_daemon, capsys):
        """Active audit but stale enforcement → allow (fail-open)."""
        import json

        import pytest

        from _common import exit_enforcement_error
        from _protocol_cache import empty_cache, write_cache

        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"  # very stale
        write_cache(str(tmp_path), cache)

        with pytest.raises(SystemExit) as exc_info:
            exit_enforcement_error(str(tmp_path), "daemon unreachable", "PreToolUse")

        assert exc_info.value.code == 0
        output = json.loads(capsys.readouterr().out)
        assert output.get("hookSpecificOutput", {}).get("permissionDecision") == "allow"

    def test_allows_when_sahjhan_dir_but_no_cache(self, tmp_path, capsys):
        """Data dir exists but no cache file → allow (fail-open)."""
        import json

        import pytest

        from _common import exit_enforcement_error

        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        # No cache file written

        with pytest.raises(SystemExit) as exc_info:
            exit_enforcement_error(str(tmp_path), "daemon unreachable", "PreToolUse")

        assert exc_info.value.code == 0
        output = json.loads(capsys.readouterr().out)
        assert output.get("hookSpecificOutput", {}).get("permissionDecision") == "allow"


class TestProtocolTrackerDaemonTeardown:
    """Tests for daemon stop when protocol reaches finalized state."""

    def test_stops_daemon_on_finalized(self, tmp_path, mock_daemon):
        """When sahjhan status returns finalized, protocol_tracker stops the daemon."""
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache

        cache = empty_cache()
        cache["state"] = "converged"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        # Create mock binary that returns finalized status and logs daemon stop
        stop_flag = tmp_path / "daemon_stopped"
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        mock_binary = bin_dir / "sahjhan-mock"
        mock_binary.write_text(
            '#!/bin/bash\n'
            'case "$*" in\n'
            '  *status*)\n'
            '    echo "state: finalized (100 events, chain valid)"\n'
            '    exit 0\n'
            '    ;;\n'
            '  *daemon*stop*)\n'
            f'    touch {stop_flag}\n'
            '    exit 0\n'
            '    ;;\n'
            'esac\n'
            'exit 0\n'
        )
        mock_binary.chmod(0o755)

        (tmp_path / "enforcement").mkdir(parents=True, exist_ok=True)
        (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True, exist_ok=True)

        env = os.environ.copy()
        env["CLAUDE_PLUGIN_ROOT"] = str(tmp_path)
        env["PATH"] = str(bin_dir) + ":" + env.get("PATH", "")

        # The hook uses ensure_sahjhan() which resolves the binary via platform triple.
        # We need to make the mock available at that path.
        # Simplest approach: create a symlink at the expected path.
        from _resolve import platform_triple
        expected_binary = bin_dir / f"sahjhan-{platform_triple()}"
        import shutil
        shutil.copy2(str(mock_binary), str(expected_binary))

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": f"{mock_binary} transition finalize"},
            "tool_response": {"exit_code": 0, "output": ""},
            "cwd": str(tmp_path),
        }
        run_enforcement_hook("protocol_tracker.py", event, cwd=str(tmp_path), env=env)

        assert stop_flag.exists(), "protocol_tracker should stop daemon when state is finalized"

    def test_does_not_stop_daemon_in_non_terminal(self, tmp_path, mock_daemon):
        """Non-terminal state -> daemon should not be stopped."""
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache

        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

        stop_flag = tmp_path / "daemon_stopped"
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        mock_binary = bin_dir / "sahjhan-mock"
        mock_binary.write_text(
            '#!/bin/bash\n'
            'case "$*" in\n'
            '  *status*)\n'
            '    echo "state: fix_loop (50 events, chain valid)"\n'
            '    exit 0\n'
            '    ;;\n'
            '  *daemon*stop*)\n'
            f'    touch {stop_flag}\n'
            '    exit 0\n'
            '    ;;\n'
            'esac\n'
            'exit 0\n'
        )
        mock_binary.chmod(0o755)

        (tmp_path / "enforcement").mkdir(parents=True, exist_ok=True)
        (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True, exist_ok=True)

        env = os.environ.copy()
        env["CLAUDE_PLUGIN_ROOT"] = str(tmp_path)

        from _resolve import platform_triple
        expected_binary = bin_dir / f"sahjhan-{platform_triple()}"
        import shutil
        shutil.copy2(str(mock_binary), str(expected_binary))

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": f"{mock_binary} status"},
            "tool_response": {"exit_code": 0, "output": ""},
            "cwd": str(tmp_path),
        }
        run_enforcement_hook("protocol_tracker.py", event, cwd=str(tmp_path), env=env)

        assert not stop_flag.exists(), "daemon should not be stopped in non-terminal state"


class TestCommitGateFreshness:
    """Tests for commit_gate.py freshness gate."""

    def test_allows_commit_when_enforcement_stale(self, tmp_path, mock_daemon):
        """Stale enforcement → commit gate passes through, no blocking."""
        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["unregistered_commits"] = ["abc1234"]
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"  # very stale
        write_cache(str(tmp_path), cache)

        event = {
            "tool_input": {"command": "git commit -m 'fix: next'"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("commit_gate.py", event)
        assert code == 0
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "allow"

    def test_allows_all_bash_when_enforcement_stale(self, tmp_path, mock_daemon):
        """Stale enforcement → even stall > 15 doesn't block."""
        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["stall"] = 20
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"  # very stale
        write_cache(str(tmp_path), cache)

        event = {
            "tool_input": {"command": "ls -la"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("commit_gate.py", event)
        assert code == 0
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "allow"


class TestPrimerFreshness:
    """What the primer does when it cannot read the protocol.

    ⚠️ **The primer has no freshness gate**, and this class asserted one. It
    was named `test_primer_exits_early_when_stale` and wrote a year-old
    `last_sahjhan_cmd`, but `primer.py` never calls `is_enforcement_fresh` —
    nothing in it reads that timestamp. It passed because the real binary ran
    `status` against a tmp directory with no ledger, exited 2, and the primer
    silently `exit_ok()`d. So a stale cache and an unreadable ledger produced
    the same answer, and the test could not tell which one it had measured.

    That indistinguishability is item 17 itself. W13 makes the degrade path
    say which, so the test now asserts the thing it was actually driving.
    """

    def test_a_status_the_primer_cannot_read_is_reported(self, tmp_path, mock_daemon):
        """No ledger → `status` exits non-zero → the primer says so.

        The cache below is deliberately stale, and deliberately irrelevant:
        keeping it documents that staleness is *not* what decides this, which
        is what the previous name got wrong.
        """
        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"  # very stale
        write_cache(str(tmp_path), cache)

        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook("primer.py", event)
        assert code == 0
        context = output.get("hookSpecificOutput", {}).get("additionalContext", "")
        assert "SAHJHAN PRIMER DEGRADED" in context
        assert "Protocol state is unknown" in context


class TestRemainingHooksFreshness:
    """Tests for freshness gate on pre_tool_hook, post_tool_hook, bash_guard."""

    def test_pre_tool_hook_skips_eval_when_stale(self, tmp_path, mock_daemon):
        """Stale enforcement → pre_tool_hook skips hook eval."""
        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"
        write_cache(str(tmp_path), cache)

        event = {
            "tool_name": "Edit",
            "tool_input": {"file_path": str(tmp_path / "src" / "main.py")},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("pre_tool_hook.py", event)
        assert code == 0
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "allow"

    def test_pre_tool_hook_still_guards_managed_paths_when_stale(self, tmp_path, mock_daemon):
        """Managed-path guard is always active, even when stale."""
        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"
        write_cache(str(tmp_path), cache)

        event = {
            "tool_name": "Write",
            "tool_input": {"file_path": str(tmp_path / "docs" / "holtz" / "STATUS.md")},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("pre_tool_hook.py", event)
        assert code == 0
        perm = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert perm == "deny"

    def test_post_tool_hook_exits_early_when_stale(self, tmp_path, mock_daemon):
        """Stale enforcement → post_tool_hook does nothing."""
        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"
        write_cache(str(tmp_path), cache)

        event = {
            "tool_name": "Edit",
            "tool_input": {"file_path": "src/main.py"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("post_tool_hook.py", event)
        assert code == 0
        assert output.get("continue") is True

    def test_bash_guard_exits_early_when_stale(self, tmp_path, mock_daemon):
        """Stale enforcement → bash_guard does not verify manifest."""
        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"
        write_cache(str(tmp_path), cache)

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "ls -la"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("bash_guard.py", event)
        assert code == 0
        assert output.get("continue") is True


class TestPreToolHookExists:
    """pre_tool_hook.py must exist as write_guard replacement."""

    def test_pre_tool_hook_exists(self):
        """pre_tool_hook.py must exist as write_guard replacement."""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "pre_tool_hook",
            os.path.join(REPO_ROOT, "enforcement", "hooks", "pre_tool_hook.py"),
        )
        assert spec is not None, "pre_tool_hook.py must exist"


class TestPrimerNoFreshnessGate:
    """Tests for primer.py freshness behavior (issue #29 R6)."""

    def test_primer_has_no_freshness_gate(self):
        """Issue #29 R6: Primer must not gate on enforcement freshness."""
        import importlib
        import inspect
        if "primer" in sys.modules:
            importlib.reload(sys.modules["primer"])
        import primer
        source = inspect.getsource(primer.main)
        assert "is_enforcement_fresh" not in source, (
            "primer.main() still contains is_enforcement_fresh gate — issue #29 R6 not fixed"
        )


class TestPostToolHookFailClosed:
    """Issue #39: post_tool_hook warns when daemon unreachable during active audit."""

    def test_warns_when_binary_unavailable_and_fresh(self, tmp_path, mock_daemon):
        """Sahjhan binary missing + fresh enforcement → warn (not silent allow)."""
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)
        _force_no_binary(tmp_path)

        event = {
            "tool_name": "Edit",
            "tool_input": {"file_path": str(tmp_path / "src" / "app.py")},
            "cwd": str(tmp_path),
        }
        env = dict(os.environ)
        env["CLAUDE_PLUGIN_ROOT"] = str(tmp_path)
        code, output, _ = run_enforcement_hook(
            "post_tool_hook.py", event, cwd=str(tmp_path), env=env,
        )
        assert code == 0
        assert "hookSpecificOutput" in output
        assert "ENFORCEMENT DEGRADED" in output.get("hookSpecificOutput", {}).get("additionalContext", "")

    def test_silent_allow_when_stale(self, tmp_path, mock_daemon):
        """Stale enforcement → silent allow (no warning)."""
        from _protocol_cache import empty_cache, write_cache
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"
        write_cache(str(tmp_path), cache)
        _force_no_binary(tmp_path)

        event = {
            "tool_name": "Edit",
            "tool_input": {"file_path": str(tmp_path / "src" / "app.py")},
            "cwd": str(tmp_path),
        }
        env = dict(os.environ)
        env["CLAUDE_PLUGIN_ROOT"] = str(tmp_path)
        code, output, _ = run_enforcement_hook(
            "post_tool_hook.py", event, cwd=str(tmp_path), env=env,
        )
        assert code == 0
        assert output.get("continue") is True
        assert output.get("suppressOutput") is True  # silent allow


class TestTransitionsToml:
    """Validate transitions.toml doesn't contain Holtz-specific paths."""

    def test_no_holtz_paths_in_command_gates(self):
        """Issue #29 R9: a gate must not reference a Holtz path the target lacks.

        The defect was gates running `mypy --explicit-package-bases
        skills/holtz/scripts/ hooks/ enforcement/hooks/`. Those paths are
        *relative*, and a gate command runs with the target project as cwd, so
        they resolved to directories that do not exist there — permanently
        blocking lens rotation and convergence for every non-Holtz audit.

        What makes that broken is the relativity, not the substring. A path
        anchored to `$CLAUDE_PLUGIN_ROOT` resolves into the installed plugin
        from any cwd, which is precisely what the variable is for and how the
        suite gates reach `verify_suite.py`. So the check is anchoring, not
        absence — and it now covers every gate that carries a `cmd`, closing
        the gap that let the `snapshot_compare` gate reference
        `skills/holtz/scripts/impact_graph.py` without ever being examined.
        """
        try:
            import tomllib
        except ModuleNotFoundError:
            import tomli as tomllib  # type: ignore[no-redef]
        toml_path = os.path.join(REPO_ROOT, "enforcement", "transitions.toml")
        with open(toml_path, "rb") as f:
            data = tomllib.load(f)

        holtz_paths = ["skills/holtz/", "enforcement/hooks/", "enforcement/scripts/"]
        checked = 0
        for transition in data.get("transitions", []):
            for gate in transition.get("gates", []):
                cmd = gate.get("cmd", "")
                if not cmd:
                    continue
                for path in holtz_paths:
                    at = cmd.find(path)
                    while at != -1:
                        checked += 1
                        prefix = cmd[:at]
                        at = cmd.find(path, at + 1)
                        assert "CLAUDE_PLUGIN_ROOT" in prefix, (
                            f"Gate command references Holtz path '{path}' "
                            f"without anchoring it to $CLAUDE_PLUGIN_ROOT, so "
                            f"it resolves against the target project's cwd and "
                            f"will not exist there: {cmd}\n"
                            f"Transition: {transition.get('command')} "
                            f"({transition.get('from')} -> {transition.get('to')})"
                        )
        assert checked, "expected at least one gate command reaching a Holtz path"


class TestBashGuardFailClosed:
    """Issue #39: bash_guard warns when daemon unreachable during active audit."""

    def test_warns_when_binary_unavailable_and_fresh(self, tmp_path, mock_daemon):
        """Sahjhan binary missing + fresh enforcement → warn."""
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)
        _force_no_binary(tmp_path)

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "ls -la"},
            "cwd": str(tmp_path),
        }
        env = dict(os.environ)
        env["CLAUDE_PLUGIN_ROOT"] = str(tmp_path)
        code, output, _ = run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=env,
        )
        assert code == 0
        assert "hookSpecificOutput" in output
        assert "ENFORCEMENT DEGRADED" in output.get("hookSpecificOutput", {}).get("additionalContext", "")

    def test_silent_allow_when_no_audit(self, tmp_path):
        """No active audit → silent allow."""
        _force_no_binary(tmp_path)

        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "ls -la"},
            "cwd": str(tmp_path),
        }
        env = dict(os.environ)
        env["CLAUDE_PLUGIN_ROOT"] = str(tmp_path)
        code, output, _ = run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=env,
        )
        assert code == 0
        assert output.get("continue") is True
        assert output.get("suppressOutput") is True
