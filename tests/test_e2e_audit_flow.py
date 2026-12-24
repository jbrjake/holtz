"""End-to-end audit flow tests — run the actual hook chain against a real
daemon and walk transitions the way Claude Code would during a Holtz audit.

These tests are how we know the whole machine actually works — not just that
individual hooks handle JSON correctly, but that a Write/Edit in fix_loop
is actually blocked, that Stop in a non-terminal state is actually blocked,
and that the TDD message the user sees is the *correct* one, not a generic
"enforcement degraded" replacement.

If these pass, the core enforcement claim of Holtz — "you cannot fix without
a failing test first" — holds end-to-end. If they fail, that claim is theater.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENFORCEMENT_HOOKS_DIR = os.path.join(REPO_ROOT, "enforcement", "hooks")

sys.path.insert(0, os.path.join(REPO_ROOT, "tests"))
from hook_runner import run_hook  # noqa: E402
from seeded_plugin import seed  # noqa: E402

pytestmark = [pytest.mark.slow, pytest.mark.integration, pytest.mark.hook_e2e]


@pytest.fixture
def real_daemon(seeded_daemon):
    """These tests start in `fix_loop`, which only the seeded copy can enter."""
    return seeded_daemon


def _run_sahjhan(real_daemon, *args, check=True):
    cmd = [
        real_daemon["binary"],
        "--config-dir", real_daemon["config_dir"],
        *args,
    ]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=real_daemon["project_root"],
        timeout=10,
    )
    if check and result.returncode != 0:
        raise RuntimeError(
            f"sahjhan failed (exit {result.returncode}):\n"
            f"cmd: {' '.join(cmd)}\n"
            f"stdout: {result.stdout}\n"
            f"stderr: {result.stderr}"
        )
    return result


def _hook_env(real_daemon):
    env = os.environ.copy()
    env["SAHJHAN_DAEMON_SOCKET"] = real_daemon["sock_path"]
    env["CLAUDE_PLUGIN_ROOT"] = real_daemon["plugin_root"]
    return env


def _invoke_hook(hook_name, event, real_daemon, *, capture_diag=False):
    script = os.path.join(real_daemon["hooks_dir"], hook_name)
    out = run_hook(
        script, event,
        cwd=real_daemon["project_root"],
        env=_hook_env(real_daemon),
    )
    if capture_diag and "_stderr" not in out:
        # run_hook already strips these on successful JSON parse; re-invoke
        # with subprocess directly when the caller wants stderr for debugging.
        import subprocess as _sp
        res = _sp.run(
            [sys.executable, script],
            input=json.dumps(event),
            capture_output=True,
            text=True,
            timeout=10,
            cwd=real_daemon["project_root"],
            env=_hook_env(real_daemon),
        )
        out["_stderr"] = res.stderr
        out["_returncode"] = res.returncode
    return out


def _read_enforcement_cache_via_daemon(real_daemon) -> dict | None:
    """Read the enforcement cache directly from the daemon socket.

    This is the exact call path pre_tool_hook takes — if this returns None
    in tests, pre_tool_hook will skip hook eval as stale.
    """
    sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
    # Force clean import so the test picks up any recent edits to the module.
    for modname in ("_protocol_cache", "_common"):
        sys.modules.pop(modname, None)
    from _protocol_cache import read_cache  # noqa: E402
    return read_cache(real_daemon["project_root"])


def _fast_forward_to_fix_loop(real_daemon) -> None:
    """Fast-forward the real daemon's ledger into fix_loop state.

    Full protocol flow (recon → audit → merge → fix_loop) requires many
    gates. For isolated E2E validation of a single gate, we:
    1. Transition idle → recon via the normal CLI
    2. Take the seeded plugin's gateless transition into fix_loop

    This bypasses the gate checks intentionally — the gate checks are
    orthogonal to what this test covers (hook wrapper correctly
    propagates sahjhan's decision to Claude Code).
    """
    _run_sahjhan(real_daemon, "ledger", "create", "--from", "run", "1", "--activate")
    _run_sahjhan(real_daemon, "transition", "run_start")
    _run_sahjhan(real_daemon, *seed("fix_loop"))
    result = _run_sahjhan(real_daemon, "--json", "status")
    data = json.loads(result.stdout)
    assert data["data"]["state"] == "fix_loop", (
        f"Fast-forward to fix_loop did not land in expected state: {data}"
    )


def _freshen_enforcement_cache(real_daemon) -> None:
    """Run protocol_tracker against a sahjhan command so the enforcement
    cache gets the `last_sahjhan_cmd` timestamp. Without this, pre_tool_hook
    sees stale enforcement and skips hook eval.
    """
    event = {
        "tool_name": "Bash",
        "tool_input": {"command": "sahjhan status"},
        "tool_response": {"exit_code": 0, "output": "recon"},
        "cwd": real_daemon["project_root"],
    }
    _invoke_hook("protocol_tracker.py", event, real_daemon)


def _record_finding_resolved(real_daemon, item_id: str, step: str = "10") -> None:
    """Append a real finding_resolved event to the active ledger."""
    _run_sahjhan(
        real_daemon, "event", "finding_resolved",
        "--field", "project=holtz",
        "--field", "run=1",
        "--field", "auditor=holtz",
        "--field", "phase=fix_loop",
        "--field", f"step={step}",
        "--field", f"id={item_id}",
        "--field", "commit_hash=abc1234",
    )


def _ledger_events(real_daemon, event_type: str) -> list[dict]:
    """Every event of one type in the active ledger, as the gates would see it."""
    result = _run_sahjhan(
        real_daemon, "query",
        f"SELECT * FROM events WHERE type='{event_type}'",
        "--format", "json",
    )
    return json.loads(result.stdout) if result.stdout.strip() else []


def _run_tracker(real_daemon, command: str) -> None:
    """Run protocol_tracker (PostToolUse) against an arbitrary Bash command."""
    _invoke_hook("protocol_tracker.py", {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "tool_response": {"exit_code": 0, "output": ""},
        "cwd": real_daemon["project_root"],
    }, real_daemon)


class TestDeferralEmitsTheDeferral:
    """#82: a deferral transition must record the deferral, not ask for it.

    `fix_commit` already auto-emits `finding_resolved` — one command, both
    facts — but the three `defer_*` transitions still made the agent run a
    second `sahjhan event finding_deferred` naming the same item. That is a
    token cost on every deferred finding, and a correctness hazard in both
    orders: record the event first and the `item_open` gate refuses the
    transition meant to record it; record only the transition and the finding
    reads open forever, so `all_findings_closed` never clears and the run
    cannot converge.

    Emitted fields are pattern-validated by the daemon on write, so this asserts
    against the real ledger rather than the config: a `reason` that failed its
    pattern would make the whole transition fail at runtime, and `defer_medium`'s
    budget gate counts exactly `reason='medium_budget'`.
    """

    def test_defer_low_records_the_deferral_itself(self, real_daemon):
        _fast_forward_to_fix_loop(real_daemon)
        _record_finding(real_daemon, finding_id="BH-101", severity="LOW")

        result = _run_sahjhan(
            real_daemon, "transition", "defer_low", "--", "BH-101", check=False
        )
        assert result.returncode == 0, (
            f"defer_low rejected:\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )

        deferred = _ledger_events(real_daemon, "finding_deferred")
        assert [event.get("id") for event in deferred] == ["BH-101"], (
            "the transition must emit the deferral; the agent should not have "
            f"to state it again. Ledger held: {deferred}"
        )
        assert deferred[0].get("reason") == "low_priority"

    def test_the_item_is_closed_for_convergence(self, real_daemon):
        """The point of emitting it: the finding stops counting as open."""
        _fast_forward_to_fix_loop(real_daemon)
        _record_finding(real_daemon, finding_id="BH-102", severity="LOW")
        _run_sahjhan(real_daemon, "transition", "defer_low", "--", "BH-102")

        open_findings = _run_sahjhan(
            real_daemon, "query",
            "SELECT count(*) AS n FROM events f WHERE f.type='finding' "
            "AND f.id NOT IN (SELECT r.id FROM events r WHERE r.type='finding_resolved') "
            "AND f.id NOT IN (SELECT d.id FROM events d WHERE d.type='finding_deferred')",
            "--format", "json",
        )
        assert json.loads(open_findings.stdout)[0]["n"] in ("0", 0), (
            "a deferred finding must not still read as open — that is what "
            f"blocks convergence. Got: {open_findings.stdout}"
        )

    def test_defer_medium_emits_the_reason_its_budget_gate_counts(
        self, real_daemon
    ):
        """`reason` is load-bearing here, not decoration.

        The MEDIUM budget gate counts `finding_deferred AND
        reason='medium_budget'`. If the emit wrote a different literal — or one
        its pattern rejected — the cap would either stop counting or the whole
        transition would fail at runtime. Four findings so the 50% cap admits
        the first deferral.
        """
        _fast_forward_to_fix_loop(real_daemon)
        for n in range(1, 5):
            _record_finding(real_daemon, finding_id=f"BH-2{n:02d}", severity="MEDIUM")

        result = _run_sahjhan(
            real_daemon, "transition", "defer_medium", "--", "BH-201", check=False
        )
        assert result.returncode == 0, (
            f"defer_medium rejected:\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )
        deferred = _ledger_events(real_daemon, "finding_deferred")
        assert [(e.get("id"), e.get("reason")) for e in deferred] == [
            ("BH-201", "medium_budget")
        ]

    def test_deferring_twice_is_still_refused(self, real_daemon):
        """The emit must not defeat the gate that made it necessary."""
        _fast_forward_to_fix_loop(real_daemon)
        _record_finding(real_daemon, finding_id="BH-103", severity="LOW")
        _run_sahjhan(real_daemon, "transition", "defer_low", "--", "BH-103")

        again = _run_sahjhan(
            real_daemon, "transition", "defer_low", "--", "BH-103", check=False
        )
        assert again.returncode != 0, (
            "item_open should refuse a second deferral of the same finding — "
            "the emit closes the item, which is the point"
        )


class TestTddGateBlocksWriteInFixLoop:
    """The flagship enforcement: Write/Edit in fix_loop without a failing test
    must be blocked with a message telling the model to record
    test_failed_before_fix first.

    If this test fails, Holtz's core TDD discipline is theater.
    """

    def test_write_blocked_in_fix_loop_without_failing_test(self, real_daemon):
        """pre_tool_hook must block a source Write in fix_loop with the
        TDD violation message."""
        _fast_forward_to_fix_loop(real_daemon)
        _freshen_enforcement_cache(real_daemon)

        # Sanity probe — confirm sahjhan's own hook eval reports block
        # before we blame the wrapper for the outcome. sahjhan exits 1 on
        # block, so don't treat that as failure here.
        probe = _run_sahjhan(
            real_daemon, "--json", "hook", "eval",
            "--event", "PreToolUse",
            "--tool", "Write",
            "--file", os.path.join(real_daemon["project_root"], "src", "app.py"),
            check=False,
        )
        probe_data = json.loads(probe.stdout)
        assert probe_data["data"]["decision"] == "block", (
            f"Sahjhan hook eval should block, but returned: {probe_data}"
        )

        event = {
            "tool_name": "Write",
            "tool_input": {
                "file_path": os.path.join(real_daemon["project_root"], "src", "app.py"),
                "content": "print('hi')\n",
            },
            "cwd": real_daemon["project_root"],
        }
        output = _invoke_hook("pre_tool_hook.py", event, real_daemon)

        hook_out = output.get("hookSpecificOutput", {})
        assert hook_out.get("permissionDecision") == "deny", (
            f"Expected deny, got: {output}"
        )
        reason = hook_out.get("permissionDecisionReason", "")
        assert "TDD" in reason or "failing test" in reason.lower(), (
            f"Block reason should surface the TDD violation instruction "
            f"so the model knows to record test_failed_before_fix. Got: {reason!r}"
        )

    def test_edit_blocked_in_fix_loop_without_failing_test(self, real_daemon):
        """Same enforcement for Edit: in fix_loop, block with TDD message."""
        _fast_forward_to_fix_loop(real_daemon)
        _freshen_enforcement_cache(real_daemon)

        event = {
            "tool_name": "Edit",
            "tool_input": {
                "file_path": os.path.join(real_daemon["project_root"], "src", "app.py"),
                "old_string": "print('hi')",
                "new_string": "print('hello')",
            },
            "cwd": real_daemon["project_root"],
        }
        output = _invoke_hook("pre_tool_hook.py", event, real_daemon)

        hook_out = output.get("hookSpecificOutput", {})
        assert hook_out.get("permissionDecision") == "deny", (
            f"Expected deny, got: {output}"
        )
        reason = hook_out.get("permissionDecisionReason", "")
        assert "TDD" in reason or "failing test" in reason.lower(), (
            f"Block reason should surface the TDD violation instruction. "
            f"Got: {reason!r}"
        )

    # The command as an agent types it; the courier is triggered by the Bash
    # line, so the test has to present the same text the host would report.
    TDD_RECORD_COMMAND = (
        "sahjhan event test_failed_before_fix "
        "--field finding_id=BH-001 --field test_name=test_something "
        "--field run=1 --field auditor=holtz --field project=holtz"
    )

    def _record_failing_test(self, real_daemon, actor=None):
        """The taught sequence: the agent records, then the courier attests.

        `test_failed_before_fix` names no actor, so it cannot release an
        actor-scoped gate on its own. `tdd_courier.py` runs outside the sandbox
        and stamps the `agent_id` the host put on the hook event.
        """
        _run_sahjhan(
            real_daemon, "event", "test_failed_before_fix",
            "--field", "finding_id=BH-001",
            "--field", "test_name=test_something",
            "--field", "run=1",
            "--field", "auditor=holtz",
            "--field", "project=holtz",
        )
        courier_event = {
            "tool_name": "Bash",
            "tool_input": {"command": self.TDD_RECORD_COMMAND},
            "tool_response": {"exit_code": 0, "stdout": "", "stderr": ""},
            "cwd": real_daemon["project_root"],
        }
        if actor is not None:
            courier_event["agent_id"] = actor
        out = _invoke_hook("tdd_courier.py", courier_event, real_daemon)
        # The courier warns rather than failing when it cannot attest. Surface
        # that here: otherwise the gate assertion below fails with no hint that
        # the evidence was never written.
        assert "NOT recorded" not in json.dumps(out), (
            f"the courier refused to attest the failing test: {out}"
        )
        return out

    def _edit_event(self, real_daemon, actor=None):
        event = {
            "tool_name": "Write",
            "tool_input": {
                "file_path": os.path.join(real_daemon["project_root"], "src", "app.py"),
                "content": "print('hi')\n",
            },
            "cwd": real_daemon["project_root"],
        }
        if actor is not None:
            event["agent_id"] = actor
        return event

    def test_write_allowed_after_the_courier_names_the_actor(self, real_daemon):
        """After the failing test is recorded *and attributed*, Write passes."""
        _fast_forward_to_fix_loop(real_daemon)
        _freshen_enforcement_cache(real_daemon)

        self._record_failing_test(real_daemon)

        output = _invoke_hook(
            "pre_tool_hook.py", self._edit_event(real_daemon), real_daemon
        )
        hook_out = output.get("hookSpecificOutput", {})
        assert hook_out.get("permissionDecision") == "allow", (
            f"After the courier attributed the failing test, Write should be "
            f"allowed. Got: {output}"
        )

    def test_a_sibling_agent_cannot_ride_another_actors_failing_test(
        self, real_daemon
    ):
        """P0.3's defect, stated as a test.

        The gate used to read a run-global `test_failed_before_fix`, so with two
        agents working each one's source edit was authorised by the other's
        failing test — which is why the fix loop had to run one-at-a-time. The
        orchestrator records here; a subagent must still be refused.
        """
        _fast_forward_to_fix_loop(real_daemon)
        _freshen_enforcement_cache(real_daemon)

        self._record_failing_test(real_daemon)

        output = _invoke_hook(
            "pre_tool_hook.py",
            self._edit_event(real_daemon, actor="agent-B"),
            real_daemon,
        )
        hook_out = output.get("hookSpecificOutput", {})
        assert hook_out.get("permissionDecision") == "deny", (
            f"agent-B recorded no failing test of its own and must not inherit "
            f"one. Got: {output}"
        )

    def test_each_agent_is_released_by_its_own_failing_test(self, real_daemon):
        """The other half: scoping must not make the gate unsatisfiable.

        A block whose escape cannot be reached is a deadlock, so the agent that
        does the work must be let through on its own evidence.
        """
        _fast_forward_to_fix_loop(real_daemon)
        _freshen_enforcement_cache(real_daemon)

        self._record_failing_test(real_daemon, actor="agent-B")

        output = _invoke_hook(
            "pre_tool_hook.py",
            self._edit_event(real_daemon, actor="agent-B"),
            real_daemon,
        )
        hook_out = output.get("hookSpecificOutput", {})
        assert hook_out.get("permissionDecision") == "allow", (
            f"agent-B recorded its own failing test and must be released by it. "
            f"Got: {output}"
        )

    def test_write_blocked_in_recon_state_without_tdd_event(self, real_daemon):
        """TDD gate only applies in fix_loop. Writes in recon must be allowed."""
        _run_sahjhan(real_daemon, "ledger", "create", "--from", "run", "1", "--activate")
        _run_sahjhan(real_daemon, "transition", "run_start")
        _freshen_enforcement_cache(real_daemon)

        event = {
            "tool_name": "Write",
            "tool_input": {
                "file_path": os.path.join(real_daemon["project_root"], "src", "app.py"),
                "content": "x\n",
            },
            "cwd": real_daemon["project_root"],
        }
        output = _invoke_hook("pre_tool_hook.py", event, real_daemon)
        hook_out = output.get("hookSpecificOutput", {})
        assert hook_out.get("permissionDecision") == "allow", (
            f"Writes outside fix_loop must be allowed. Got: {output}"
        )

    def test_test_file_write_allowed_in_fix_loop(self, real_daemon):
        """Writing test files is allowed in fix_loop (filter exempts tests/**)."""
        _fast_forward_to_fix_loop(real_daemon)
        _freshen_enforcement_cache(real_daemon)

        event = {
            "tool_name": "Write",
            "tool_input": {
                "file_path": os.path.join(
                    real_daemon["project_root"], "tests", "test_new.py",
                ),
                "content": "def test_x(): assert False\n",
            },
            "cwd": real_daemon["project_root"],
        }
        output = _invoke_hook("pre_tool_hook.py", event, real_daemon)

        hook_out = output.get("hookSpecificOutput", {})
        assert hook_out.get("permissionDecision") == "allow", (
            f"Test file writes should be exempt from TDD gate. Got: {output}"
        )


class TestStopGateBlocksInNonTerminalStates:
    """Stop hook must block the session from exiting while an audit is
    mid-flight — otherwise the user can walk away in fix_loop and ship
    an incomplete audit. Real-daemon tests previously only asserted
    the hook "didn't crash"; this class asserts the actual block.
    """

    def test_stop_blocked_in_recon_state(self, real_daemon):
        """Stop in recon must block with a message naming the state."""
        _run_sahjhan(real_daemon, "ledger", "create", "--from", "run", "1", "--activate")
        _run_sahjhan(real_daemon, "transition", "run_start")
        _freshen_enforcement_cache(real_daemon)

        event = {
            "stop_hook_type": "Stop",
            "stopHookInput": {"description": "test stop"},
            "cwd": real_daemon["project_root"],
        }
        output = _invoke_hook("stop_hook.py", event, real_daemon)

        decision = output.get("decision")
        assert decision == "block", (
            f"Stop in recon must block. Got: {output}"
        )
        reason = output.get("reason", "")
        assert "recon" in reason.lower() or "audit" in reason.lower(), (
            f"Block reason should name the state. Got: {reason!r}"
        )

    def test_stop_blocked_in_fix_loop_state(self, real_daemon):
        """Stop in fix_loop must block — user cannot walk away mid-fix."""
        _fast_forward_to_fix_loop(real_daemon)
        _freshen_enforcement_cache(real_daemon)

        event = {
            "stop_hook_type": "Stop",
            "stopHookInput": {"description": "test stop"},
            "cwd": real_daemon["project_root"],
        }
        output = _invoke_hook("stop_hook.py", event, real_daemon)

        decision = output.get("decision")
        assert decision == "block", (
            f"Stop in fix_loop must block. Got: {output}"
        )
        reason = output.get("reason", "")
        assert "fix_loop" in reason.lower() or "audit" in reason.lower(), (
            f"Block reason should name the state. Got: {reason!r}"
        )


class TestTerminatedAuditRecovery:
    """When the daemon dies mid-audit, the ledger is unrecoverable.
    Primer writes a terminated marker; subsequent tool calls are
    guided toward removing .sahjhan/ to start fresh. This test
    class verifies the recovery path the primer advertises actually
    works — the user can rm the data dir to unstick themselves.
    """

    def _make_terminated_project(self, tmp_path) -> str:
        """Create a terminated-audit fixture (no real daemon needed)."""
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True)
        (sahjhan_dir / "terminated").write_text(
            "reason: daemon_pid_dead\n"
            "detected_by: test\n"
        )
        return str(tmp_path)

    def test_primer_announces_termination_and_recovery(self, tmp_path):
        import subprocess
        project = self._make_terminated_project(tmp_path)
        event = {"cwd": project, "user_prompt": "anything"}
        hook = os.path.join(ENFORCEMENT_HOOKS_DIR, "primer.py")
        result = subprocess.run(
            [sys.executable, hook],
            input=json.dumps(event),
            capture_output=True, text=True, timeout=5,
            cwd=project,
            env={**os.environ, "CLAUDE_PLUGIN_ROOT": REPO_ROOT},
        )
        output = json.loads(result.stdout) if result.stdout.strip() else {}
        context = output.get("hookSpecificOutput", {}).get("additionalContext", "")
        assert "AUDIT TERMINATED" in context, (
            f"Primer must announce termination when marker exists. "
            f"Got: {output}"
        )
        # Recovery path must be discoverable from the message.
        assert "holtz-start" in context, (
            f"Primer must tell the user the word that arms the next audit. "
            f"Got: {context!r}"
        )

    def test_rm_recovery_allowed_when_audit_terminated(self, tmp_path):
        """Once the audit is terminated, ``rm -rf docs/holtz/.sahjhan/``
        is the recovery step. The primer instructs the user to do it
        and the bash_guard/managed-path guards must not block it."""
        import subprocess
        project = self._make_terminated_project(tmp_path)
        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "rm -rf docs/holtz/.sahjhan/"},
            "cwd": project,
        }
        hook = os.path.join(ENFORCEMENT_HOOKS_DIR, "_sahjhan_bootstrap.py")
        result = subprocess.run(
            [sys.executable, hook],
            input=json.dumps(event),
            capture_output=True, text=True, timeout=5,
            cwd=project,
            env={**os.environ, "CLAUDE_PLUGIN_ROOT": REPO_ROOT},
        )
        output = json.loads(result.stdout) if result.stdout.strip() else {}
        decision = output.get("hookSpecificOutput", {}).get("permissionDecision")
        assert decision == "allow", (
            f"Recovery rm must be allowed when audit is terminated. "
            f"Got: {output}"
        )


class TestFullAuditLifecycle:
    """Walk the transitions a real user hits: init → recon → fix_loop →
    terminal. Asserts the hook chain doesn't silently allow what should
    be blocked at each state and doesn't block what should pass.
    """

    def test_read_always_allowed_in_fix_loop(self, real_daemon):
        """Read must always pass through — read guards were removed when
        secrets moved to daemon memory. If Reads get blocked, the session
        is bricked (issue #55)."""
        _fast_forward_to_fix_loop(real_daemon)
        _freshen_enforcement_cache(real_daemon)

        event = {
            "tool_name": "Read",
            "tool_input": {
                "file_path": os.path.join(real_daemon["project_root"], "anything.py"),
            },
            "cwd": real_daemon["project_root"],
        }
        # _daemon_lifecycle is the hook that enforces passthrough tools
        output = _invoke_hook("_daemon_lifecycle.py", event, real_daemon)
        hook_out = output.get("hookSpecificOutput", {})
        assert hook_out.get("permissionDecision") == "allow", (
            f"Read must always pass through. Got: {output}"
        )

    def test_managed_path_write_blocked(self, real_daemon):
        """Writes to Sahjhan-managed docs (STATUS.md, PUNCHLIST.md) must
        be blocked by pre_tool_hook even in idle — they are rendered
        from the ledger and must not be edited directly.
        """
        # Idle daemon — no transitions yet
        event = {
            "tool_name": "Write",
            "tool_input": {
                "file_path": os.path.join(
                    real_daemon["project_root"], "docs", "holtz", "STATUS.md",
                ),
                "content": "fake status",
            },
            "cwd": real_daemon["project_root"],
        }
        output = _invoke_hook("pre_tool_hook.py", event, real_daemon)
        hook_out = output.get("hookSpecificOutput", {})
        assert hook_out.get("permissionDecision") == "deny", (
            f"Write to managed STATUS.md must be denied. Got: {output}"
        )
        reason = hook_out.get("permissionDecisionReason", "")
        assert "managed" in reason.lower() or "sahjhan" in reason.lower(), (
            f"Block reason should explain the path is managed. Got: {reason!r}"
        )

    def test_user_prompt_submit_primer_on_idle(self, real_daemon):
        """Primer hook on UserPromptSubmit should not inject anything when
        no audit is in progress (data_dir is there, but daemon is idle)."""
        event = {
            "cwd": real_daemon["project_root"],
            "user_prompt": "test",
        }
        output = _invoke_hook("primer.py", event, real_daemon)
        # Primer exits_ok silently when idle. No assistant-visible context.
        raw = output.get("_empty") or output.get("hookSpecificOutput", {}).get(
            "additionalContext", ""
        )
        # Either empty output (silent exit_ok) or no additionalContext
        assert output.get("_returncode", 0) == 0
        if isinstance(raw, str) and raw:
            # If primer DID inject, it shouldn't claim an active audit
            assert "AUDIT TERMINATED" not in raw, (
                f"Primer should not claim termination in idle state. Got: {raw!r}"
            )

    def test_commit_gate_blocks_unregistered_git_commit_in_fix_loop(self, real_daemon):
        """In fix_loop, git commit without prior `transition fix_commit`
        must be blocked by commit_gate so the fix isn't atomic-escaped
        (see CHANGELOG for run 19 incidents)."""
        _fast_forward_to_fix_loop(real_daemon)
        _freshen_enforcement_cache(real_daemon)

        # Simulate a prior PostToolUse for a git commit that wasn't registered
        # through a fix_commit transition — this populates the enforcement
        # cache with an unregistered_commits entry the commit_gate checks.
        git_commit_event = {
            "tool_name": "Bash",
            "tool_input": {"command": "git commit -m 'fix: something'"},
            "tool_response": {
                "exit_code": 0,
                "output": "[main abc1234] fix: something\n",
            },
            "cwd": real_daemon["project_root"],
        }
        _invoke_hook("protocol_tracker.py", git_commit_event, real_daemon)

        # Now attempting another git commit without fix_commit should block
        commit_event = {
            "tool_name": "Bash",
            "tool_input": {"command": "git commit -m 'fix: another'"},
            "cwd": real_daemon["project_root"],
        }
        output = _invoke_hook("commit_gate.py", commit_event, real_daemon)
        hook_out = output.get("hookSpecificOutput", {})
        assert hook_out.get("permissionDecision") == "deny", (
            f"commit_gate must block unregistered git commit in fix_loop. "
            f"Got: {output}"
        )
        reason = hook_out.get("permissionDecisionReason", "")
        assert "fix_commit" in reason.lower() or "unregistered" in reason.lower(), (
            f"Block reason should name the missing transition. Got: {reason!r}"
        )

    def test_nohup_sahjhan_is_recognized_as_sahjhan_cmd(self):
        """phase-recon.md prescribes:

            nohup sahjhan --config-dir X daemon start > /tmp/log 2>&1 &

        ``is_sahjhan_cmd`` is the shared helper that lets commit_gate,
        bash_guard, and protocol_tracker skip the stall/manifest-verify
        paths for legitimate sahjhan invocations. If ``nohup sahjhan``
        isn't recognized, protocol_tracker won't record the
        last_sahjhan_cmd timestamp (so enforcement looks stale), the
        stall counter ticks on the daemon start, and bash_guard runs a
        spurious manifest verify against a half-written state dir.
        """
        sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
        # Clear prior imports in case they leaked from other tests.
        for m in ("_protocol_cache", "_common"):
            sys.modules.pop(m, None)
        from _protocol_cache import is_sahjhan_cmd  # noqa: E402

        cases = [
            "nohup sahjhan --config-dir enforcement daemon start",
            "nohup sahjhan --config-dir enforcement daemon start > /tmp/sahjhan-daemon.log 2>&1 &",
            "env SAHJHAN_DAEMON_SOCKET=x nohup sahjhan daemon start",
        ]
        for cmd in cases:
            assert is_sahjhan_cmd(cmd), (
                f"is_sahjhan_cmd should recognize nohup-wrapped sahjhan: {cmd!r}"
            )

    def test_managed_dir_writes_other_than_setup_still_blocked(self, tmp_path):
        """The daemon-init-pid exemption must be narrow. Attempts to cp
        OTHER files into .sahjhan/ still need to be denied — otherwise
        the exemption becomes a bypass for writing to the ledger."""
        import subprocess
        (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True)

        hostile_commands = [
            # Copying something OTHER than daemon.pid → init pid
            "cp /etc/hostname docs/holtz/.sahjhan/daemon-init-pid",
            # Copying daemon.pid to a DIFFERENT filename
            "cp docs/holtz/.sahjhan/daemon.pid docs/holtz/.sahjhan/ledger.jsonl",
            # Writing to ledger directly
            "cp /tmp/forged docs/holtz/.sahjhan/ledger.jsonl",
            # Chained form that tries to smuggle the exemption
            "cp docs/holtz/.sahjhan/daemon.pid docs/holtz/.sahjhan/daemon-init-pid && cp /tmp/x docs/holtz/.sahjhan/ledger.jsonl",
        ]
        hook = os.path.join(ENFORCEMENT_HOOKS_DIR, "_sahjhan_bootstrap.py")
        for cmd in hostile_commands:
            event = {
                "tool_name": "Bash",
                "tool_input": {"command": cmd},
                "cwd": str(tmp_path),
            }
            result = subprocess.run(
                [sys.executable, hook],
                input=json.dumps(event),
                capture_output=True, text=True, timeout=5,
                cwd=str(tmp_path),
                env={**os.environ, "CLAUDE_PLUGIN_ROOT": REPO_ROOT},
            )
            output = json.loads(result.stdout) if result.stdout.strip() else {}
            decision = output.get("hookSpecificOutput", {}).get("permissionDecision")
            assert decision == "deny", (
                f"Hostile command should be denied: {cmd!r}. Got: {output}"
            )

    def test_daemon_init_pid_setup_cp_is_allowed(self, tmp_path):
        """phase-recon.md tells the user to run:

            cp docs/holtz/.sahjhan/daemon.pid docs/holtz/.sahjhan/daemon-init-pid

        This is a protocol-setup step — _daemon_lifecycle.py needs the
        daemon-init-pid file to distinguish the original daemon from a
        restart. The bootstrap hook's MANAGED_DATA guard protects the
        .sahjhan/ directory from arbitrary writes, but this specific cp
        is exactly what the skill prescribes. If the guard blocks it,
        the model follows the skill and gets stuck on the very first
        session before the audit even starts.
        """
        import subprocess
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True)
        (sahjhan_dir / "daemon.pid").write_text("12345\n")

        event = {
            "tool_name": "Bash",
            "tool_input": {
                "command": (
                    "cp docs/holtz/.sahjhan/daemon.pid "
                    "docs/holtz/.sahjhan/daemon-init-pid"
                ),
            },
            "cwd": str(tmp_path),
        }
        hook = os.path.join(ENFORCEMENT_HOOKS_DIR, "_sahjhan_bootstrap.py")
        result = subprocess.run(
            [sys.executable, hook],
            input=json.dumps(event),
            capture_output=True,
            text=True,
            timeout=10,
            cwd=str(tmp_path),
            env={**os.environ, "CLAUDE_PLUGIN_ROOT": REPO_ROOT},
        )
        output = json.loads(result.stdout) if result.stdout.strip() else {}
        hook_out = output.get("hookSpecificOutput", {})
        decision = hook_out.get("permissionDecision")
        assert decision == "allow", (
            f"The SKILL-prescribed daemon-init-pid setup cp must be "
            f"allowed by _sahjhan_bootstrap. Got: {hook_out!r}"
        )

    def test_user_prompt_submit_primer_injects_state_during_audit(self, real_daemon):
        """During an active audit, primer must inject current state so the
        model knows where it is after /clear or compaction."""
        _run_sahjhan(real_daemon, "ledger", "create", "--from", "run", "1", "--activate")
        _run_sahjhan(real_daemon, "transition", "run_start")
        _freshen_enforcement_cache(real_daemon)

        event = {
            "cwd": real_daemon["project_root"],
            "user_prompt": "continue the audit",
        }
        output = _invoke_hook("primer.py", event, real_daemon)
        hook_out = output.get("hookSpecificOutput", {})
        context = hook_out.get("additionalContext", "")
        assert "recon" in context.lower() or "sahjhan resume" in context.lower(), (
            f"Primer must inject resume context during active audit. Got: {output}"
        )


class TestAwaitingHumanPauseRoundTrip:
    """#69: pause/resume must work end-to-end against the real binary + tomls.

    fix_loop --pause--> awaiting_human (Stop now allowed, daemon preserved)
    --resume--> fix_loop. This proves the real sahjhan binary parses the new
    transitions and that the session survives a pause (unlike `daemon stop`).
    """

    def test_pause_allows_stop_then_resume_returns_to_fix_loop(self, real_daemon):
        _fast_forward_to_fix_loop(real_daemon)

        # Enter the pause — no gates, must succeed against the real binary.
        _run_sahjhan(real_daemon, "transition", "pause")
        status = json.loads(_run_sahjhan(real_daemon, "--json", "status").stdout)
        assert status["data"]["state"] == "awaiting_human", (
            f"pause should land in awaiting_human, got: {status['data']['state']}"
        )

        # Sync the enforcement cache to the paused state, then Stop must be allowed.
        _freshen_enforcement_cache(real_daemon)
        stop_out = _invoke_hook("stop_hook.py", {"cwd": real_daemon["project_root"]}, real_daemon)
        assert stop_out.get("decision") != "block", (
            f"Stop must be allowed in awaiting_human, got: {stop_out}"
        )

        # The primer surfaces the paused state and how to resume.
        primer_out = _invoke_hook(
            "primer.py",
            {"cwd": real_daemon["project_root"], "user_prompt": "quick question"},
            real_daemon,
        )
        primer_ctx = primer_out.get("hookSpecificOutput", {}).get("additionalContext", "")
        assert "awaiting_human" in primer_ctx.lower() or "paused" in primer_ctx.lower(), (
            f"Primer should surface the paused state, got: {primer_ctx}"
        )

        # The daemon (session key) survived the pause — resume returns to fix_loop.
        _run_sahjhan(real_daemon, "transition", "resume")
        status = json.loads(_run_sahjhan(real_daemon, "--json", "status").stdout)
        assert status["data"]["state"] == "fix_loop", (
            f"resume should return to fix_loop, got: {status['data']['state']}"
        )


class TestEventCountFilterSourceEdit:
    """#70 item 7: the fix_loop_stall monitor counts only source_edit events, so
    a burst of file reads (investigation) no longer trips the "N events" nudge.

    Proves the whole chain end-to-end: holtz hooks.toml event_types filter +
    the sahjhan >= 0.17.0 engine that honors it. Under the old count-all
    behavior, 20 reads (> the old threshold of 20) would have fired the warning.
    """

    def test_file_reads_do_not_trip_source_edit_monitor(self, real_daemon):
        _fast_forward_to_fix_loop(real_daemon)

        # Record a burst of reads with NO source edits.
        for i in range(20):
            _run_sahjhan(
                real_daemon, "event", "file_read",
                "--field", f"file_path=src/mod_{i}.py",
                "--field", "tool=Read",
            )

        result = _run_sahjhan(
            real_daemon, "--json", "hook", "eval", "--event", "PreToolUse", "--tool", "Read",
            check=False,
        )
        data = json.loads(result.stdout)
        warnings = data["data"].get("monitor_warnings", [])
        assert not any(w.get("name") == "fix_loop_stall" for w in warnings), (
            f"file reads (0 source edits) must not trip fix_loop_stall, got: {warnings}"
        )

    def test_source_edits_do_trip_the_monitor(self, real_daemon):
        _fast_forward_to_fix_loop(real_daemon)

        # 12 source edits reach the threshold.
        for i in range(12):
            _run_sahjhan(
                real_daemon, "event", "source_edit",
                "--field", f"file_path=src/mod_{i}.py",
                "--field", "tool=Edit",
            )

        result = _run_sahjhan(
            real_daemon, "--json", "hook", "eval", "--event", "PreToolUse", "--tool", "Read",
            check=False,
        )
        data = json.loads(result.stdout)
        warnings = data["data"].get("monitor_warnings", [])
        stall = next((w for w in warnings if w.get("name") == "fix_loop_stall"), None)
        assert stall is not None, (
            f"12 source edits should trip fix_loop_stall, got warnings: {warnings}"
        )
        assert "12 source edits" in stall.get("message", ""), (
            f"count should reflect source edits only, got: {stall.get('message')}"
        )


def _record_finding(real_daemon, finding_id="BH-001", severity="HIGH"):
    """Record a `finding` event so the ledger has an open item to resolve.

    `severity` is a parameter because the deferral gates read it: `defer_low`
    accepts only LOW, `defer_medium` only MEDIUM.
    """
    _run_sahjhan(
        real_daemon, "event", "finding",
        "--field", "project=holtz", "--field", "run=1", "--field", "auditor=holtz",
        "--field", "phase=audit", "--field", "step=7", "--field", f"id={finding_id}",
        "--field", f"severity={severity}", "--field", "category=bug/logic",
        "--field", "location=x.py:1", "--field", "perspective=component",
        "--field", "description=d",
        "--field", "reachability=user_reachable",
    )


def _record_suite_green(real_daemon):
    """Prove the suite green on this tree, the way the fix loop does.

    `fix_commit`'s suite gate is a ledger read (`verify_suite.py --check`), so
    driving the transition means producing the evidence rather than making a
    trivially-true pytest command. A one-test suite is the suite, run by real
    pytest (D-v leaves no stand-in command); the hash, the daemon call, and the
    `restricted` write are all real — which is the point, since a test that
    stubbed those would stop exercising the gate.

    Both halves of the taught sequence run: `--record` in the agent's shell,
    which under the sandbox cannot reach the daemon, and then the PostToolUse
    courier that turns its output into the ledger entry. Recording the event
    directly here would leave the channel the fix loop actually uses untested,
    which is the shape `test-the-taught-sequence-not-just-the-gate` describes.
    """
    root = real_daemon["project_root"]
    os.makedirs(os.path.join(root, "tests"), exist_ok=True)
    with open(os.path.join(root, "tests", "test_green.py"), "w", encoding="utf-8") as fh:
        fh.write("def test_green():\n    assert True\n")
    with open(os.path.join(root, ".gitignore"), "w", encoding="utf-8") as fh:
        fh.write("__pycache__/\n")
    script = os.path.join(real_daemon["scripts_dir"], "verify_suite.py")
    env = os.environ.copy()
    env["SAHJHAN_DAEMON_SOCKET"] = real_daemon["sock_path"]
    env["HOLTZ_PYTHON"] = sys.executable
    result = subprocess.run(
        [sys.executable, script, "--record"],
        cwd=root, capture_output=True, text=True, env=env, timeout=60,
    )
    assert result.returncode == 0, (
        f"verify_suite --record failed:\n{result.stdout}\n{result.stderr}"
    )
    courier = subprocess.run(
        [sys.executable, os.path.join(real_daemon["hooks_dir"], "suite_courier.py")],
        input=json.dumps({
            "tool_name": "Bash",
            "tool_input": {"command": f"python3 {script} --record"},
            "tool_response": {"output": result.stdout, "exit_code": 0},
            "cwd": root,
        }),
        capture_output=True, text=True, env=env, timeout=60,
    )
    assert courier.returncode == 0, courier.stderr
    assert "NOT recorded" not in courier.stdout, courier.stdout


def _satisfy_fix_commit_gates(real_daemon, finding_id="BH-001", failing_test=True):
    """Record the per-fix TDD events fix_commit requires (the finding's failing
    test, then blast_radius + hardening_complete since the last transition), plus
    the suite_green its suite gate reads. ``failing_test=False`` leaves out the
    first, for the test of its gate."""
    if failing_test:
        record = [
            "event", "test_failed_before_fix", "--field", f"finding_id={finding_id}",
            "--field", "test_name=test_x", "--field", "project=holtz", "--field", "run=1",
            "--field", "auditor=holtz",
        ]
        _run_sahjhan(real_daemon, *record)
        out = _invoke_hook("tdd_courier.py", {
            "tool_name": "Bash",
            "tool_input": {"command": "sahjhan " + " ".join(record)},
            "tool_response": {"exit_code": 0, "stdout": "", "stderr": ""},
            "cwd": real_daemon["project_root"],
        }, real_daemon)
        assert "NOT recorded" not in json.dumps(out), out
    _run_sahjhan(
        real_daemon, "event", "blast_radius",
        "--field", "project=holtz", "--field", "run=1", "--field", "auditor=holtz",
        "--field", "phase=fix_loop", "--field", "step=10",
        "--field", "target_node=x.py", "--field", "depth=2",
        "--field", "affected_count=1", "--field", f"finding_id={finding_id}",
    )
    _run_sahjhan(
        real_daemon, "event", "hardening_complete",
        "--field", "project=holtz", "--field", "run=1", "--field", "auditor=holtz",
        "--field", "phase=fix_loop", "--field", "step=10",
        "--field", f"finding_id={finding_id}",
        "--field", "edge_cases_tested=1", "--field", "tests_added=1",
    )
    # Last: the tree hash covers HEAD and the working tree, and everything the
    # ledger writes above lives under docs/holtz/, which the hash excludes.
    _record_suite_green(real_daemon)


def _git_init_with_commit(root, message):
    """Init a git repo at `root` with one commit whose message contains the
    finding id (so the fix_commit `git log | grep item_id` gate passes)."""
    for args in (
        ["git", "init", "-q"],
        ["git", "config", "user.email", "t@t.com"],
        ["git", "config", "user.name", "t"],
        ["git", "commit", "-q", "--allow-empty", "-m", message],
    ):
        subprocess.run(args, cwd=root, check=True, capture_output=True, text=True)


def _finding_resolved_events(real_daemon):
    """Return the finding_resolved rows. `--json query` emits a plain JSON
    array of row objects."""
    result = _run_sahjhan(
        real_daemon, "--json", "query",
        "SELECT id, commit_hash FROM events WHERE type='finding_resolved'",
    )
    return json.loads(result.stdout)


class TestFixCommitAutoEmitsFindingResolved:
    """Regression guard: the fix_commit transition must AUTO-EMIT
    finding_resolved for its item (sahjhan >= 0.18.0 transition emits).

    The bug: an audit could run the full TDD loop, commit N fixes, and record N
    fix_commit *transitions* while recording ZERO finding_resolved *events* —
    the transition writes a state_transition, not a finding_resolved, and the
    enforced Per-Item Fix Procedure never recorded one. STATUS then showed
    "Resolved: 0", PUNCHLIST showed every finding OPEN, and the
    perspective/pattern/convergence gates (which read finding_resolved) could
    never pass, so the run could not converge despite all commits and TDD events
    being present.

    The fix makes fix_commit emit finding_resolved itself — one atomic command
    records both, with no second, redundant `event finding_resolved` from the
    agent. This test drives the REAL holtz config + real binary end-to-end.
    """

    def _drive_to_fix_commit(self, real_daemon, monkeypatch, finding_id="BH-001"):
        # Gates run in the `sahjhan transition` subprocess env; a trivially-true
        # lint command lets us exercise the transition without a real linter.
        # CLAUDE_PLUGIN_ROOT is how the suite gate finds verify_suite.py — the
        # gate command fails loudly rather than silently if it is unset.
        monkeypatch.setenv("HOLTZ_LINT", "true")
        monkeypatch.setenv("CLAUDE_PLUGIN_ROOT", real_daemon["plugin_root"])
        _git_init_with_commit(
            real_daemon["project_root"], f"fix(x): resolve {finding_id}"
        )
        _fast_forward_to_fix_loop(real_daemon)
        _record_finding(real_daemon, finding_id)
        _satisfy_fix_commit_gates(real_daemon, finding_id)

    def test_fix_commit_emits_finding_resolved(self, real_daemon, monkeypatch):
        self._drive_to_fix_commit(real_daemon, monkeypatch, "BH-001")

        # Before the transition: no resolution recorded.
        assert _finding_resolved_events(real_daemon) == []

        result = _run_sahjhan(real_daemon, "transition", "fix_commit", "BH-001")
        assert "fix_loop" in result.stdout, f"transition should succeed: {result.stdout}"

        rows = _finding_resolved_events(real_daemon)
        assert len(rows) == 1, (
            f"fix_commit must auto-emit exactly one finding_resolved; got: {rows}"
        )
        assert rows[0]["id"] == "BH-001", "emitted resolution must carry the item id"
        # commit_hash is derived from HEAD (7-hex short hash).
        assert re.fullmatch(r"[0-9a-f]{7,40}", rows[0]["commit_hash"] or ""), (
            f"commit_hash must come from git HEAD, got: {rows[0].get('commit_hash')!r}"
        )

    def test_emitted_resolution_clears_open_findings_query(self, real_daemon, monkeypatch):
        """The perspective-completion gate's open-findings query must reach 0
        after the fix_commit — proving the emit actually resolves the finding."""
        self._drive_to_fix_commit(real_daemon, monkeypatch, "BH-001")
        _run_sahjhan(real_daemon, "transition", "fix_commit", "BH-001")

        result = _run_sahjhan(
            real_daemon, "--json", "query",
            "SELECT count(*) AS open FROM events f WHERE f.type='finding' "
            "AND f.id NOT IN (SELECT id FROM events WHERE type='finding_resolved') "
            "AND f.id NOT IN (SELECT id FROM events WHERE type='finding_deferred')",
        )
        open_count = int(json.loads(result.stdout)[0]["open"])
        assert open_count == 0, (
            f"after fix_commit auto-emit, no findings should remain open; got {open_count}"
        )


class TestCommitGatePatternCounterDerivation:
    """#77: 'pattern analysis overdue' must be driven by the LEDGER
    (finding_resolved since the last pattern analysis) — the same fact the
    pattern_check transition gate reads — not by a cache counter that
    token-matching kept in a separate, drifting mirror.

    The commit gate is where that value surfaces on every Bash call, so it is
    still where the derivation is observable. It advises rather than denies: the
    round is owed at `iteration_boundary` and `set complete perspective`, and
    the deadlock property (block ⇒ escape ready) belongs to those, asserted by
    `test_iteration_boundary_and_pattern_check_are_never_both_shut` below.

    These assert observable *enforcement behavior* through the subprocess
    commit_gate hook (a trusted daemon caller) rather than reading the
    enforcement cache in-process — the pytest process is not a trusted caller,
    so a direct enforcement_read is refused by design.
    """

    def _commit_decision(self, real_daemon, msg: str) -> dict:
        return _invoke_hook("commit_gate.py", {
            "tool_input": {"command": f"git commit -m {msg!r}"},
            "cwd": real_daemon["project_root"],
        }, real_daemon).get("hookSpecificOutput", {})

    def test_the_advisory_boundary_tracks_the_ledger(self, real_daemon):
        """The boundary is the ledger count: silent at 2 findings resolved and
        advising at 3 — proving the value driving it is derived from
        finding_resolved events, not a token mirror."""
        _fast_forward_to_fix_loop(real_daemon)
        _record_finding_resolved(real_daemon, "BH-001")
        _record_finding_resolved(real_daemon, "BH-002")
        _freshen_enforcement_cache(real_daemon)  # protocol_tracker derives -> 2

        quiet = self._commit_decision(real_daemon, "fix: BH-002")
        assert "pattern_check" not in quiet.get("additionalContext", ""), (
            f"2 findings resolved (< 3) must owe no round; got {quiet}"
        )

        _record_finding_resolved(real_daemon, "BH-003")
        _freshen_enforcement_cache(real_daemon)  # derives -> 3

        advised = self._commit_decision(real_daemon, "fix: BH-003")
        assert advised.get("permissionDecision") == "allow", (
            f"A verified fix must still be recordable; got {advised}"
        )
        assert "pattern_check" in advised.get("additionalContext", ""), (
            f"3 findings resolved must raise the pattern advisory; got {advised}"
        )

    def test_diagnostics_do_not_move_the_counter(self, real_daemon):
        """Failure modes 1 & 2: read-only diagnostics that merely MENTION
        `fix_commit` / `pattern_check` as tokens must neither inflate the counter
        (spurious obligation) nor reset it (silent skip)."""
        _fast_forward_to_fix_loop(real_daemon)
        _record_finding_resolved(real_daemon, "BH-001")
        _record_finding_resolved(real_daemon, "BH-002")

        # Mode 1: the old mirror would inflate on each `fix_commit` token. The
        # ledger truth is 2, so nothing is owed after any number of them.
        _run_tracker(real_daemon, "sahjhan gate check fix_commit")
        _run_tracker(real_daemon, "sahjhan gate check fix_commit")
        _run_tracker(real_daemon, "sahjhan gate check fix_commit")
        quiet = self._commit_decision(real_daemon, "fix: BH-002")
        assert "pattern_check" not in quiet.get("additionalContext", ""), (
            f"diagnostics mentioning fix_commit must not inflate the counter into "
            f"a spurious obligation; got {quiet}"
        )

        # Mode 2: a diagnostic mentioning `pattern_check` must NOT zero the
        # counter. Bring the ledger to 3, then run such a diagnostic to freshen:
        # the derived counter is 3, so the round is (correctly) still owed.
        _record_finding_resolved(real_daemon, "BH-003")
        _run_tracker(real_daemon, "sahjhan gate check pattern_check")
        advised = self._commit_decision(real_daemon, "fix: BH-003")
        assert "pattern_check" in advised.get("additionalContext", ""), (
            f"a diagnostic mentioning pattern_check must not silently reset the "
            f"ledger-derived count of 3; got {advised}"
        )

    def test_a_verified_fix_is_never_held_back_by_an_owed_round(self, real_daemon):
        """The commit lands between a fix that is written, verified and green
        and the ledger entry naming it. Nothing is protected by stopping there,
        and one measured commit blocked that way turned a 4.9-min fix into 24.0."""
        _fast_forward_to_fix_loop(real_daemon)
        for finding_id in ("BH-001", "BH-002", "BH-003", "BH-004"):
            _record_finding_resolved(real_daemon, finding_id)
        _freshen_enforcement_cache(real_daemon)

        decision = self._commit_decision(real_daemon, "fix: BH-004")
        assert decision.get("permissionDecision") == "allow", (
            f"A pattern round was owed and the commit was denied: {decision}"
        )

    def test_iteration_boundary_and_pattern_check_are_never_both_shut(
        self, real_daemon
    ):
        """#82: the same deadlock, reachable from the other direction.

        `iteration_boundary` blocks while pattern analysis is overdue and names
        `pattern_check` as the way out — but it used to count `fix_commit`
        *transitions* while `pattern_check` counted `finding_resolved`. Resolve
        three findings without three fix_commit transitions (the standalone
        path SKILL.md teaches, and what a failed `emits` leaves behind) and the
        two counts disagree; disagree the wrong way and both doors are shut.

        They now reference one named query with opposite expectations, so this
        asserts the property that makes the deadlock unreachable: at any ledger
        state, exactly one of the two is open.
        """
        # Asserted per *gate*, not per transition, and that distinction is the
        # test. The property #82 established is about one predicate —
        # `pattern_analysis_overdue`, read with opposite expectations at the
        # two commands. `iteration_boundary` also carries an unrelated
        # full-suite gate, so "is the transition open?" would answer a
        # different question and would break the moment any gate is added for
        # any reason. What must never happen is the *pattern* gate being shut
        # at both commands at once; an independent gate whose escape is an
        # unconditional action (`verify_suite.py --record --scope full`) is not
        # a deadlock, because running it is always available.
        #
        # `gate check` is a diagnostic: it exits 0 whatever the verdict.
        def _blocked(command: str) -> bool:
            result = _run_sahjhan(
                real_daemon, "--json", "gate", "check", command, check=False
            )
            payload = json.loads(result.stdout)["data"]
            gates = payload.get("gates") or [
                gate
                for candidate in payload.get("candidates", [])
                for gate in candidate.get("gates", [])
            ]
            overdue = [
                gate for gate in gates
                if "pattern_analysis_overdue" in gate.get("description", "")
            ]
            assert len(overdue) == 1, (
                f"gate check {command} should carry exactly one "
                f"pattern_analysis_overdue gate, got: {gates}"
            )
            return not overdue[0]["passed"]

        _fast_forward_to_fix_loop(real_daemon)

        # Under three: leaving the iteration is fine, analysing is premature.
        _record_finding_resolved(real_daemon, "BH-001")
        assert _blocked("pattern_check"), "pattern_check must not be ready at 1"
        assert not _blocked(
            "iteration_boundary"
        ), "iteration_boundary must be open before analysis is due"

        # At three, the doors swap — note that no fix_commit transition has been
        # recorded at all, which is exactly the case the old predicate missed.
        _record_finding_resolved(real_daemon, "BH-002")
        _record_finding_resolved(real_daemon, "BH-003")
        assert not _blocked(
            "pattern_check"
        ), "pattern_check must be ready at 3 resolved findings"
        assert _blocked("iteration_boundary"), (
            "iteration_boundary must block once pattern analysis is overdue, "
            "including when the findings were resolved without a fix_commit "
            "transition — the divergence #82 closed"
        )
