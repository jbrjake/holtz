"""Contract tests: every command the skill tells the agent to run must pass the hook.

Issue #53 root cause: tests verified code paths but not the actual commands from
skill files. Three consecutive broken releases shipped because no test used the
real commands from phase-recon.md and SKILL.md.

This file is the fix. Every sahjhan command extracted from skill/reference docs
gets a test here. If a skill file changes, this file must be updated.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from hook_runner import run_hook

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "enforcement" / "hooks"))

from _resolve import SAHJHAN_CHECKSUMS  # noqa: E402

pytestmark = pytest.mark.contract

HOOK = "enforcement/hooks/_sahjhan_bootstrap.py"


def _run_hook(event: dict) -> dict:
    """Run the bootstrap hook with a given event dict, return parsed output."""
    return run_hook(HOOK, event)


def _assert_allowed(command: str, context: str = "") -> None:
    """Assert that a Bash command is allowed through the bootstrap hook."""
    event = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "cwd": "/tmp/fake-cwd",
    }
    output = _run_hook(event)
    decision = output["hookSpecificOutput"]["permissionDecision"]
    reason = output["hookSpecificOutput"].get("permissionDecisionReason", "")
    assert decision == "allow", (
        f"Command BLOCKED but should be ALLOWED.\n"
        f"  Command: {command}\n"
        f"  Context: {context}\n"
        f"  Reason:  {reason}"
    )


def _assert_blocked(command: str, context: str = "") -> None:
    """Assert that a Bash command is blocked by the bootstrap hook."""
    event = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "cwd": "/tmp/fake-cwd",
    }
    output = _run_hook(event)
    decision = output["hookSpecificOutput"]["permissionDecision"]
    assert decision == "deny", (
        f"Command ALLOWED but should be BLOCKED.\n"
        f"  Command: {command}\n"
        f"  Context: {context}"
    )


# ---------------------------------------------------------------------------
# Contract commands: extracted from phase-recon.md Step 0 initialization
# ---------------------------------------------------------------------------

class TestPhaseReconInitSequence:
    """Every command from phase-recon.md Step 0 must be allowed."""

    def test_sahjhan_init(self):
        _assert_allowed("sahjhan init", "phase-recon.md: first command in init sequence")

    def test_sahjhan_init_with_config_dir(self):
        _assert_allowed(
            'sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" init',
            "SKILL.md: init with --config-dir (plugin context)",
        )


    def test_ledger_create(self):
        _assert_allowed(
            "sahjhan ledger create --from run 1 --activate",
            "phase-recon.md: ledger create for run 1",
        )

    def test_ledger_create_higher_run(self):
        _assert_allowed(
            "sahjhan ledger create --from run 15 --activate",
            "phase-recon.md: ledger create for arbitrary run number",
        )

    def test_transition_run_start(self):
        _assert_allowed(
            "sahjhan transition run_start",
            "phase-recon.md: transition to run_start",
        )

    def test_event_recon_step(self):
        _assert_allowed(
            "sahjhan event recon_step --field project=holtz --field run=1 "
            "--field auditor=holtz --field phase=recon --field step=0 "
            "--field artifact_path=docs/holtz/recon/step0-project-overview.md",
            "phase-recon.md: record recon step event",
        )

    def test_event_recon_finding(self):
        _assert_allowed(
            'sahjhan event recon_finding --field project=holtz --field run=1 '
            '--field auditor=holtz --field phase=recon --field step=0 '
            '--field topic=architecture --field content="Four layers"',
            "phase-recon.md: record recon finding event",
        )


class TestPhaseReconQuizStage:
    """Step 5 (#73) stages quiz questions via quiz_stage.py — the bootstrap must
    allow these non-sahjhan Bash commands, or recon quiz generation is blocked.

    These invoke ``${CLAUDE_PLUGIN_ROOT}/skills/...quiz_stage.py``; the out-of-tree
    script guard expands that variable from the hook's env, so the test runs the
    hook with CLAUDE_PLUGIN_ROOT + cwd set exactly as Claude Code does — otherwise
    the guard can't read the (real, in-tree) script and blocks conservatively.
    """

    _REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _assert_allowed_in_plugin(self, command: str, context: str) -> None:
        event = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": self._REPO}
        output = run_hook(
            HOOK, event, cwd=self._REPO, env={**os.environ, "CLAUDE_PLUGIN_ROOT": self._REPO}
        )
        decision = output["hookSpecificOutput"]["permissionDecision"]
        reason = output["hookSpecificOutput"].get("permissionDecisionReason", "")
        assert decision == "allow", f"BLOCKED but should be ALLOWED.\n  {context}\n  {reason}"

    def test_quiz_stage_question(self):
        self._assert_allowed_in_plugin(
            'python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/quiz_stage.py '
            '--lens component --question "What does save() use?" --answer B '
            '--option "shutil" --option "tempfile + os.replace" '
            '--option "open w" --option "json.dump" '
            '--source "impact_graph.py::ImpactGraph.save" '
            '--keyword ImpactGraph --keyword save --keyword atomic',
            "phase-recon.md Step 5: stage one quiz question",
        )

    def test_quiz_stage_finalize(self):
        self._assert_allowed_in_plugin(
            "python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/quiz_stage.py --finalize",
            "phase-recon.md Step 5: finalize the quiz bank",
        )


class TestBoundaryCheck(TestPhaseReconQuizStage):
    """Recon's very first command has to survive the bootstrap hook.

    A block here is the worst possible one: the agent is told to run this
    before anything else, so a refusal stops the audit at step zero with a
    message about script readability rather than about the boundary.
    """

    def test_boundary_check(self):
        self._assert_allowed_in_plugin(
            'python3 "$CLAUDE_PLUGIN_ROOT/skills/holtz/scripts/boundary_check.py"',
            "phase-recon.md and SKILL.md step 0: confirm the boundary first",
        )


class TestVerifySuite(TestPhaseReconQuizStage):
    """The fix loop's suite commands must survive the bootstrap hook.

    `verify_suite.py` lives under `enforcement/`, which the hook protects from
    *writes*. Running it is not writing to it, but the distinction is exactly
    the sort a guard gets wrong, and a block here would be fatal: `--record` is
    the only way to satisfy the `fix_commit` suite gate, so an agent that
    cannot run it cannot commit a fix at all — a gate whose printed escape the
    enforcement layer itself refuses.
    """

    def test_record_affected(self):
        self._assert_allowed_in_plugin(
            "python3 ${CLAUDE_PLUGIN_ROOT}/enforcement/scripts/verify_suite.py "
            "--record --scope affected",
            "phase-fix-loop.md steps 5 and 12: prove the suite green",
        )

    def test_record_full(self):
        self._assert_allowed_in_plugin(
            "python3 ${CLAUDE_PLUGIN_ROOT}/enforcement/scripts/verify_suite.py "
            "--record --scope full",
            "phase-fix-loop.md: before iteration_boundary / lens completion",
        )

    def test_check_affected(self):
        self._assert_allowed_in_plugin(
            "python3 ${CLAUDE_PLUGIN_ROOT}/enforcement/scripts/verify_suite.py "
            "--check --scope affected",
            "phase-fix-loop.md step 10: orchestrator validates without re-running",
        )

    def test_pattern_round_record(self):
        """Same shape, same stakes: it is the only way to close a round.

        `pattern_analysis_complete` is restricted, so a block here would leave
        the round unrecordable and `iteration_boundary` permanently blocked.
        """
        self._assert_allowed_in_plugin(
            "python3 ${CLAUDE_PLUGIN_ROOT}/enforcement/scripts/pattern_round.py "
            "--record --siblings-found 4",
            "phase-fix-loop.md step 11.5: close the pattern round",
        )


# ---------------------------------------------------------------------------
# Contract commands: extracted from SKILL.md quick reference
# ---------------------------------------------------------------------------

class TestSkillMdQuickReference:
    """Every canonical CLI command from SKILL.md must be allowed."""

    def test_init(self):
        _assert_allowed("sahjhan init", "SKILL.md quick reference")

    def test_ledger_create(self):
        _assert_allowed(
            "sahjhan ledger create --from run 1 --activate",
            "SKILL.md quick reference",
        )

    def test_event_finding(self):
        _assert_allowed(
            "sahjhan event finding --field project=holtz --field run=1 "
            "--field auditor=holtz --field phase=audit --field step=7 "
            "--field id=BH-001 --field severity=HIGH --field category=doc/drift "
            '--field location="README.md:108" --field perspective=public-contract '
            "--field reachability=user_reachable "
            '--field description="Pattern count stale"',
            "SKILL.md: event finding",
        )

    def test_event_finding_resolved(self):
        _assert_allowed(
            "sahjhan event finding_resolved --field project=holtz --field run=1 "
            "--field auditor=holtz --field phase=fix_loop --field step=10 "
            "--field id=BH-001 --field commit_hash=abc1234",
            "SKILL.md: event finding_resolved",
        )

    def test_event_recon_finding(self):
        _assert_allowed(
            "sahjhan event recon_finding --field project=holtz --field run=1 "
            "--field auditor=holtz --field phase=recon --field step=0 "
            '--field topic=architecture --field content="Four layers..."',
            "SKILL.md: event recon_finding",
        )

    def test_event_audit_claim(self):
        _assert_allowed(
            "sahjhan event audit_claim --field project=holtz --field run=1 "
            "--field auditor=holtz --field phase=audit --field step=6 "
            '--field source="README.md:15" --field claim="Supports 13 lenses" '
            '--field verdict=VERIFIED --field evidence="..."',
            "SKILL.md: event audit_claim",
        )

    def test_transition_run_start(self):
        _assert_allowed("sahjhan transition run_start", "SKILL.md: transitions")

    def test_transition_recon_complete(self):
        _assert_allowed("sahjhan transition recon_complete", "SKILL.md: transitions")

    def test_transition_audit_complete(self):
        _assert_allowed("sahjhan transition audit_complete", "SKILL.md: transitions")

    def test_transition_merge_complete(self):
        _assert_allowed("sahjhan transition merge_complete", "SKILL.md: transitions")

    def test_transition_fix_commit(self):
        _assert_allowed("sahjhan transition fix_commit", "SKILL.md: transitions")

    def test_transition_fix_commit_positional_item(self):
        # phase-fix-loop.md: the fix_commit item id is POSITIONAL (the CLI
        # rejects --item-id); `-- BH-NNN` also works. #70 item 6.
        _assert_allowed("sahjhan transition fix_commit BH-001", "phase-fix-loop.md")
        _assert_allowed("sahjhan transition fix_commit -- BH-001", "phase-fix-loop.md")

    def test_transition_pause_resume(self):
        # #69: the reversible awaiting_human pause/resume commands.
        _assert_allowed("sahjhan transition pause", "awaiting_human pause")
        _assert_allowed("sahjhan transition resume", "awaiting_human resume")

    def test_set_complete_perspective(self):
        _assert_allowed(
            "sahjhan set complete perspective component",
            "SKILL.md: set complete perspective",
        )

    def test_transition_lens_rotate(self):
        _assert_allowed("sahjhan transition lens_rotate component", "SKILL.md: transitions")

    def test_transition_converge(self):
        _assert_allowed("sahjhan transition converge", "SKILL.md: transitions")

    def test_transition_finalize(self):
        _assert_allowed("sahjhan transition finalize", "SKILL.md: transitions")

    def test_status(self):
        _assert_allowed("sahjhan status", "SKILL.md: status check")

    def test_gate_check_converge(self):
        _assert_allowed("sahjhan gate check converge", "SKILL.md: gate check")

    def test_set_status_perspective(self):
        _assert_allowed("sahjhan set status perspective", "SKILL.md: set status")

    def test_ledger_checkpoint(self):
        _assert_allowed(
            "sahjhan ledger checkpoint --snapshot pre-clear",
            "SKILL.md: ledger checkpoint",
        )

    def test_event_fix_start(self):
        _assert_allowed(
            "sahjhan event fix_start --field project=holtz --field run=1 "
            "--field auditor=holtz --field finding_id=BH-001",
            "SKILL.md: event fix_start",
        )

    def test_event_blast_radius(self):
        _assert_allowed(
            "sahjhan event blast_radius --field project=holtz --field run=1 "
            "--field auditor=holtz --field phase=fix_loop --field step=10 "
            "--field target_node=module.py --field depth=2 "
            "--field affected_count=5 --field finding_id=BH-001",
            "SKILL.md: event blast_radius",
        )

    def test_event_hardening_complete(self):
        _assert_allowed(
            "sahjhan event hardening_complete --field project=holtz --field run=1 "
            "--field auditor=holtz --field phase=fix_loop --field step=10 "
            "--field finding_id=BH-001 --field edge_cases_tested=3 --field tests_added=2",
            "SKILL.md: event hardening_complete",
        )

    def test_event_iteration_complete(self):
        _assert_allowed(
            "sahjhan event iteration_complete --field project=holtz --field run=1 "
            "--field auditor=holtz --field phase=fix_loop --field step=10 "
            "--field perspective=component --field items_resolved=3 --field items_remaining=2 "
            "--field test_count=50 --field tests_passed=true",
            "SKILL.md: event iteration_complete",
        )

    def test_event_snapshot(self):
        _assert_allowed(
            "sahjhan event snapshot --field key=pre_audit_edge_count --field value=28",
            "SKILL.md: event snapshot",
        )

    def test_event_justine_dispatched(self):
        _assert_allowed(
            "sahjhan event justine_dispatched --field project=holtz --field run=1 "
            "--field auditor=holtz --field mode=full",
            "SKILL.md: event justine_dispatched",
        )

    def test_event_merge_agent_dispatched(self):
        _assert_allowed(
            "sahjhan event merge_agent_dispatched --field project=holtz --field run=1 "
            "--field auditor=holtz",
            "SKILL.md: event merge_agent_dispatched",
        )

    def test_render(self):
        _assert_allowed("sahjhan render", "SKILL.md: render subcommand in allowlist")

    def test_manifest_verify(self):
        _assert_allowed(
            "sahjhan manifest verify",
            "SKILL.md: manifest verify (used by bash_guard.py)",
        )


# ---------------------------------------------------------------------------
# Contract commands: convergence flow transitions from phase-convergence.md
# ---------------------------------------------------------------------------

class TestConvergenceFlowTransitions:
    """Every transition in the convergence flow must be allowed."""

    def test_transition_all_perspectives(self):
        _assert_allowed(
            "sahjhan transition all_perspectives",
            "phase-convergence.md: perspective_clean -> all_perspectives_clean",
        )

    def test_transition_final_sweep_start(self):
        _assert_allowed(
            "sahjhan transition final_sweep_start",
            "phase-convergence.md: all_perspectives_clean -> final_sweep",
        )

    def test_transition_sweep_dirty(self):
        _assert_allowed(
            "sahjhan transition sweep_dirty",
            "phase-convergence.md: final_sweep -> fix_loop (dirty sweep)",
        )

    def test_transition_confirm_convergence(self):
        _assert_allowed(
            "sahjhan transition confirm_convergence",
            "phase-convergence.md: final_sweep_clean -> converged",
        )


# ---------------------------------------------------------------------------
# Contract commands: finalize events from phase-finalize.md
# ---------------------------------------------------------------------------

class TestFinalizeEvents:
    """Events required by the finalize gate must be allowed."""

    def test_event_baseline_updated(self):
        _assert_allowed(
            "sahjhan event baseline_updated --field project=holtz --field run=1 "
            '--field auditor=holtz --field sections_changed="Module Dependencies"',
            "phase-finalize.md: baseline_updated event after Step 17",
        )

    def test_event_living_punchlist_updated(self):
        _assert_allowed(
            "sahjhan event living_punchlist_updated --field project=holtz --field run=1 "
            "--field auditor=holtz --field patterns_added=2 --field hotspots_updated=3",
            "phase-finalize.md: living_punchlist_updated event after Step 19",
        )

    @pytest.mark.parametrize("outcome", ["staged", "no_new_patterns"])
    def test_event_pattern_contribution_complete(self, outcome):
        _assert_allowed(
            "sahjhan event pattern_contribution_complete --field project=holtz --field run=1 "
            f"--field auditor=holtz --field patterns_submitted=0 --field outcome={outcome}",
            "phase-finalize.md: pattern_contribution_complete event in Step 18",
        )


# ---------------------------------------------------------------------------
# Contract: commands that must remain BLOCKED
# ---------------------------------------------------------------------------

class TestBlockedContractCommands:
    """Commands the skill says never to run must remain blocked."""

    def test_reset_blocked(self):
        _assert_blocked("sahjhan reset --confirm", "SKILL.md: never run reset")

    def test_daemon_stop_blocked(self, tmp_path, mock_daemon):
        """daemon stop stays blocked mid-audit. The graduated policy (#57)
        allows it only when the audit is idle/finalized/terminated or the
        daemon is dead — an active-state live daemon is the contract case."""
        mock_daemon.state = {"active": True, "state": "fix_loop"}
        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "sahjhan daemon stop"},
            "cwd": str(tmp_path),
        }
        output = _run_hook(event)
        decision = output["hookSpecificOutput"]["permissionDecision"]
        assert decision == "deny", "daemon stop must stay blocked mid-audit"

    def test_bare_sahjhan_blocked(self):
        _assert_blocked("sahjhan", "No subcommand should be blocked")

    def test_quiz_exhaustion_resolution_blocked(self):
        """#81: the agent must not clear its own exhausted lens quiz.

        A lens quiz exists so "I looked again" means the code was re-read.
        `quiz_exhausted_resolved` says a human accepted a lens that failed to
        demonstrate that, so it is the one event the agent must not record.
        `restricted = true` cannot express this — that admits trusted hooks,
        and no hook can attest a human decision — so the write path is closed
        here instead, leaving the user's own `! sahjhan …` as the only way in
        (phase-convergence.md).
        """
        _assert_blocked(
            "sahjhan --config-dir enforcement event quiz_exhausted_resolved "
            "--field project=holtz --field run=1 --field auditor=holtz "
            "--field perspective=concurrency --field resolution=human_reviewed",
            "phase-convergence.md: only the user may clear an exhausted quiz",
        )

    def test_a_lens_completion_written_by_hand_is_blocked(self):
        """The row says a lens met its gates, and only `set complete` asks them."""
        output = _run_hook({
            "tool_name": "Bash",
            "tool_input": {"command": (
                "sahjhan --config-dir enforcement event set_member_complete "
                "--field set=perspective --field member=component"
            )},
            "cwd": "/tmp/fake-cwd",
        })["hookSpecificOutput"]
        assert output["permissionDecision"] == "deny", output
        assert "set complete perspective <lens>" in output["permissionDecisionReason"], (
            f"the refusal does not name the command to run instead: {output}"
        )

    @pytest.mark.parametrize("runner", [
        "command", "exec", "exec -a x", "nice", "nice -n 5", "nohup", "setsid", "time -p",
        "timeout 5", "timeout -k 1 5", "env -u FOO", "env -i A=b", "/usr/bin/env", "sudo -u me",
        "stdbuf -o L", "caffeinate -t 9", "xargs -n 1", "timeout 5 nice",
    ])
    def test_sahjhan_behind_a_runner_is_still_sahjhan(self, runner: str):
        """A command that runs its operand does not change what is run."""
        _assert_blocked(
            f"{runner} sahjhan event quiz_exhausted_resolved --field resolution=x",
            "the event only a person may record",
        )
        _assert_allowed(f"{runner} sahjhan status", "an allowed subcommand, wrapped")

    @pytest.mark.parametrize("triple", sorted(SAHJHAN_CHECKSUMS))
    @pytest.mark.parametrize("spelling", [
        "sahjhan-{triple}", "/plugin/bin/sahjhan-{triple}",
        '"$CLAUDE_PLUGIN_ROOT/bin/sahjhan-{triple}"', "timeout 5 bin/sahjhan-{triple}",
    ])
    def test_a_platform_binary_name_is_still_sahjhan(self, triple: str, spelling: str):
        """``bin/`` holds the engine under these names, and the primer prints one."""
        engine = spelling.replace("{triple}", triple)
        _assert_blocked(
            f"{engine} event quiz_exhausted_resolved --field resolution=x",
            "the event only a person may record",
        )
        _assert_blocked(f"{engine} reseal", "a subcommand no agent may run")
        _assert_allowed(f"{engine} status", "an allowed subcommand")

    @pytest.mark.parametrize("command", [
        "cat docs/sahjhan-notes.md", "/tmp/sahjhan-test/run.sh reseal", "sahjhandler reseal",
    ])
    def test_a_name_that_only_starts_like_the_engines_is_left_alone(self, command: str):
        _assert_allowed(command, "nothing here runs sahjhan")

    @pytest.mark.parametrize("command", [
        "command -v sahjhan", "command -V sahjhan", "timeout 5 grep sahjhan notes.md",
        "nice grep -rn sahjhan docs", "env", "exec", "timeout 5",
    ])
    def test_a_runner_that_does_not_run_sahjhan_is_left_alone(self, command: str):
        _assert_allowed(command, "nothing here runs sahjhan")

    def test_other_event_types_still_allowed(self):
        """The denial is per-event-type, not a blanket ban on `event`."""
        _assert_allowed(
            "sahjhan --config-dir enforcement event finding --field id=BH-001",
            "denying one event type must not close the `event` verb",
        )

    @pytest.mark.parametrize("prefix", ["! ", "!", "!  "])
    def test_quiz_resolution_block_survives_bang_prefix(self, prefix: str):
        """`!` must not smuggle the command past the guard.

        Bash's `!` negates a pipeline's exit status — it does not stop the
        command running. The guard used to see tokens[0] == "!" and report "not
        a sahjhan command", so a single character reopened every second-level
        block. The user's own `! sahjhan …` still works because Claude Code
        runs it directly rather than as a tool call, which is the whole basis
        of the human-only channel; if the agent's tool-call path also honoured
        the prefix, that channel would be fiction.
        """
        _assert_blocked(
            f"{prefix}sahjhan --config-dir enforcement "
            "event quiz_exhausted_resolved --field resolution=human_reviewed",
            "a bang prefix must not bypass a second-level block",
        )


@pytest.fixture
def audited(tmp_path):
    """A project with an audit, and an edited copy of the protocol in reach:
    at ``copy/enforcement``, and through the symlink ``link``."""
    (tmp_path / ".git").mkdir()  # what every hook anchors the project on
    (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True)
    copy = tmp_path / "copy" / "enforcement"
    copy.mkdir(parents=True)
    (copy / "protocol.toml").write_text("", encoding="utf-8")
    (tmp_path / "link").symlink_to(copy, target_is_directory=True)
    (tmp_path / "own").symlink_to(REPO_ROOT / "enforcement", target_is_directory=True)

    def decide(command: str, cwd: str = "") -> tuple[str, str]:
        where = str(tmp_path / cwd)
        output = run_hook(
            str(REPO_ROOT / HOOK),
            {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": where},
            cwd=where, env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(REPO_ROOT)},
        )["hookSpecificOutput"]
        return output["permissionDecision"], output.get("permissionDecisionReason", "")

    return tmp_path, decide


@pytest.mark.hook_e2e
class TestAnAuditRunsOnOneConfig:
    """A run ledger carries no seal, so the engine accepts a transition taken
    under any config. An agent that copies ``enforcement/`` and removes the
    gates could walk its own audit to the end."""

    OWN = '--config-dir "$CLAUDE_PLUGIN_ROOT/enforcement"'

    @pytest.mark.parametrize("command", [
        "sahjhan --config-dir {root}/copy/enforcement transition converge",
        "sahjhan --config-dir={root}/copy/enforcement transition converge",
        "sahjhan transition converge --config-dir {root}/copy/enforcement",
        "sahjhan --config-dir '{root}/copy/enforcement' event finding --field id=BH-001",
        "sahjhan --config-dir copy/enforcement transition converge",
        "sahjhan --config-dir {root}/link transition converge",
        'C={root}/copy/enforcement; sahjhan --config-dir "$C" transition converge',
        'sahjhan --config-dir "$HOLTZ_TEST_UNSET" transition converge',
        'sahjhan --config-dir "$(pwd)/copy/enforcement" transition converge',
        "/p/bin/sahjhan-x86_64-apple-darwin --config-dir {root}/copy/enforcement transition converge",
        "cd copy && sahjhan transition converge",
        "cd copy && sahjhan --config-dir enforcement transition converge",
        "env -C copy sahjhan transition converge",
        "timeout 60 sahjhan --config-dir {root}/copy/enforcement transition converge",
        "bash -c 'sahjhan --config-dir {root}/copy/enforcement transition converge'",
        "CLAUDE_PLUGIN_ROOT={root}/copy sahjhan {own} transition converge",
        "export CLAUDE_PLUGIN_ROOT={root}/copy; sahjhan --config-dir {repo}/enforcement transition converge",
    ])
    def test_a_foreign_config_dir_is_refused(self, audited, command: str):
        root, decide = audited
        command = (command.replace("{root}", str(root)).replace("{own}", self.OWN)
                   .replace("{repo}", str(REPO_ROOT)))
        decision, reason = decide(command)
        assert decision == "deny", command
        assert self.OWN in reason, f"the refusal does not name the config to use: {reason}"

    def test_the_default_is_a_foreign_config_dir_where_a_copy_sits(self, audited):
        """With no flag the engine reads ``./enforcement``."""
        _, decide = audited
        assert decide("sahjhan transition converge", cwd="copy")[0] == "deny"

    @pytest.mark.parametrize("command", [
        "sahjhan {own} transition converge",
        'sahjhan --config-dir "${CLAUDE_PLUGIN_ROOT}/enforcement" status',
        "sahjhan --config-dir {repo}/enforcement status 2>&1 | tail -3",
        "sahjhan --config-dir={repo}/enforcement status",
        "sahjhan --config-dir own status",
        "cd copy && sahjhan {own} status",
        'CLAUDE_PLUGIN_ROOT={repo} sahjhan {own} status',
        "sahjhan status",
        "sahjhan --config-dir /some/path --help",
        'sahjhan {own} event finding --field description="--config-dir /tmp/x"',
        "echo sahjhan --config-dir /tmp/x transition converge",
    ])
    def test_the_audit_s_own_config_is_allowed(self, audited, command: str):
        _, decide = audited
        command = command.replace("{own}", self.OWN).replace("{repo}", str(REPO_ROOT))
        decision, reason = decide(command)
        assert decision == "allow", f"{command}\n{reason}"

    def test_every_taught_spelling_is_allowed(self, audited):
        import taught_commands as tc

        spelled = {
            match
            for path in tc.markdown_files() for span in tc.command_spans(path)
            for match in re.findall(r"--config-dir[ =]\S+", span.text)
        }
        assert spelled, "no skill file teaches --config-dir"
        _, decide = audited
        for form in sorted(spelled):
            decision, reason = decide(f"sahjhan {form} status")
            assert decision == "allow", f"{form}\n{reason}"

    def test_another_project_s_protocol_is_not_holtz_s_to_police(self, tmp_path):
        output = run_hook(str(REPO_ROOT / HOOK), {
            "tool_name": "Bash", "cwd": str(tmp_path),
            "tool_input": {"command": "sahjhan --config-dir protocol status"},
        }, cwd=str(tmp_path))["hookSpecificOutput"]
        assert output["permissionDecision"] == "allow", output


# ---------------------------------------------------------------------------
# Shell idiom combinatorial tests
# Issue #53: real agent commands use redirects, pipes, backgrounding.
# Every allowed subcommand must work with every common shell idiom.
# ---------------------------------------------------------------------------

# Representative subcommands (covers all categories: simple, multi-token, --field)
_REPRESENTATIVE_SUBCMDS = [
    ("sahjhan init", "init"),
    ("sahjhan status", "status"),
    ("sahjhan daemon start", "daemon start"),
    ("sahjhan transition run_start", "transition"),
    ("sahjhan ledger create --from run 1 --activate", "ledger create"),
    ("sahjhan gate check converge", "gate check"),
    ("sahjhan event finding --field id=BH-001 --field severity=HIGH", "event with fields"),
]

# Common shell idioms that get appended to commands
_SHELL_IDIOMS = [
    # Redirects
    ("2>&1", "stderr to stdout"),
    ("2>/dev/null", "stderr to devnull"),
    (">/dev/null 2>&1", "stdout+stderr to devnull"),
    ("> /tmp/out.log", "stdout to file"),
    ("1>&2", "stdout to stderr"),
    ("&>/dev/null", "combined redirect to devnull"),
    ("2>/tmp/err.log", "stderr to file"),
    # Backgrounding
    ("&", "trailing ampersand"),
    # Pipes
    ("| cat", "pipe to cat"),
    ("| head -20", "pipe to head"),
]

# Shell idioms that wrap the ENTIRE command (prefix + suffix)
_SHELL_WRAPPER_IDIOMS = [
    ("nohup ", " &", "nohup wrapper with background"),
    ("nohup ", " > /dev/null 2>&1 &", "nohup full redirect and background"),
]

# Idioms that chain a second command after the sahjhan command
_SHELL_CHAIN_IDIOMS = [
    ("; echo done", "semicolon chain"),
    ("&& echo ok", "and-chain"),
    ("|| echo fail", "or-chain"),
    # W15 / item 30. The matrix carried ``&`` only as a trailing suffix
    # (``_SHELL_IDIOMS``, "trailing ampersand") — never as the separator it
    # also is. That gap is precisely why a split pattern omitting single
    # ``&`` passed this file for the whole life of the guard: every guard
    # keyed on a first token was reading ``A`` in ``A & B``.
    ("& echo done", "ampersand chain"),
]

# Idioms that put another command *before* the sahjhan one (W12 / item 34).
#
# The shape a fix subagent naturally writes — run the test, then record that it
# failed — and the one `phase-fix-loop.md` invited by teaching that step without
# the "alone on its own Bash line" warning its three siblings carry. The
# PreToolUse hook must keep allowing it: the line is legitimate work and
# blocking it would be worse than not crediting it. What changed in W12 is that
# `tdd_courier` now *says* the evidence row was not written, instead of exiting
# 0 in silence — see `test_recorded_command_shapes.py`.
_SHELL_PREFIX_CHAIN_IDIOMS = [
    ("pytest -q tests/test_x.py; ", "test run before"),
    ("ruff check . && ", "lint before"),
]


@pytest.mark.parametrize(
    "base_cmd,cmd_label",
    _REPRESENTATIVE_SUBCMDS,
    ids=[label for _, label in _REPRESENTATIVE_SUBCMDS],
)
@pytest.mark.parametrize(
    "idiom,idiom_label",
    _SHELL_IDIOMS,
    ids=[label for _, label in _SHELL_IDIOMS],
)
def test_subcmd_with_shell_idiom(base_cmd, cmd_label, idiom, idiom_label):
    """Every allowed subcommand + shell idiom combination must be allowed."""
    command = f"{base_cmd} {idiom}"
    _assert_allowed(command, f"{cmd_label} + {idiom_label}")


# Help flag must work with all subcommands
@pytest.mark.parametrize(
    "base_cmd,cmd_label",
    _REPRESENTATIVE_SUBCMDS,
    ids=[label for _, label in _REPRESENTATIVE_SUBCMDS],
)
def test_subcmd_with_help_flag(base_cmd, cmd_label):
    """Every allowed subcommand with --help appended must be allowed."""
    _assert_allowed(f"{base_cmd} --help", f"{cmd_label} --help")


# Wrapper idioms (nohup ... &) must work with all subcommands
@pytest.mark.parametrize(
    "base_cmd,cmd_label",
    _REPRESENTATIVE_SUBCMDS,
    ids=[label for _, label in _REPRESENTATIVE_SUBCMDS],
)
@pytest.mark.parametrize(
    "prefix,suffix,idiom_label",
    _SHELL_WRAPPER_IDIOMS,
    ids=[label for _, _, label in _SHELL_WRAPPER_IDIOMS],
)
def test_subcmd_with_wrapper_idiom(base_cmd, cmd_label, prefix, suffix, idiom_label):
    """Every allowed subcommand wrapped with nohup/& must be allowed."""
    command = f"{prefix}{base_cmd}{suffix}"
    _assert_allowed(command, f"{cmd_label} + {idiom_label}")


# Chain idioms (; echo done, && echo ok) must work with all subcommands
@pytest.mark.parametrize(
    "base_cmd,cmd_label",
    _REPRESENTATIVE_SUBCMDS,
    ids=[label for _, label in _REPRESENTATIVE_SUBCMDS],
)
@pytest.mark.parametrize(
    "chain,chain_label",
    _SHELL_CHAIN_IDIOMS,
    ids=[label for _, label in _SHELL_CHAIN_IDIOMS],
)
def test_subcmd_with_chain_idiom(base_cmd, cmd_label, chain, chain_label):
    """Every allowed subcommand + chained second command must be allowed."""
    command = f"{base_cmd} {chain}"
    _assert_allowed(command, f"{cmd_label} + {chain_label}")


# Prefix chains (pytest ...; sahjhan ...) must work with all subcommands
@pytest.mark.parametrize(
    "base_cmd,cmd_label",
    _REPRESENTATIVE_SUBCMDS,
    ids=[label for _, label in _REPRESENTATIVE_SUBCMDS],
)
@pytest.mark.parametrize(
    "prefix,prefix_label",
    _SHELL_PREFIX_CHAIN_IDIOMS,
    ids=[label for _, label in _SHELL_PREFIX_CHAIN_IDIOMS],
)
def test_subcmd_with_prefix_chain_idiom(base_cmd, cmd_label, prefix, prefix_label):
    """Every allowed subcommand preceded by other work must still be allowed."""
    command = f"{prefix}{base_cmd}"
    _assert_allowed(command, f"{prefix_label} + {cmd_label}")


# Bare sahjhan with help flags
def test_bare_sahjhan_help():
    _assert_allowed("sahjhan --help", "bare sahjhan --help")


def test_bare_sahjhan_short_help():
    _assert_allowed("sahjhan -h", "bare sahjhan -h")


# Version flag must bypass enforcement like help
def test_bare_sahjhan_version():
    _assert_allowed("sahjhan --version", "bare sahjhan --version")


@pytest.mark.parametrize(
    "base_cmd,cmd_label",
    _REPRESENTATIVE_SUBCMDS,
    ids=[label for _, label in _REPRESENTATIVE_SUBCMDS],
)
def test_subcmd_with_version_flag(base_cmd, cmd_label):
    """Every allowed subcommand with --version appended must be allowed."""
    _assert_allowed(f"{base_cmd} --version", f"{cmd_label} --version")


# ---------------------------------------------------------------------------
# First-run smoke test: full initialization sequence through the hook
# ---------------------------------------------------------------------------

class TestFirstRunInitSequence:
    """Simulate the complete first-run initialization sequence from phase-recon.md.

    Every command in order, as the agent would type them on a project with
    no prior .sahjhan/ directory. This is the sequence that was broken in
    issue #53.
    """

    # The exact commands from phase-recon.md Step 0, in order.
    # Both the --config-dir variant (plugin context) and the bare variant
    # (local dev) must be allowed.
    INIT_SEQUENCE = [
        'sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" init',
        'nohup sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" daemon start > /tmp/sahjhan-daemon.log 2>&1 &',
        'sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" ledger create --from run 1 --activate',
        'sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition run_start',
    ]

    @pytest.mark.parametrize("command", INIT_SEQUENCE)
    def test_init_sequence_command_allowed(self, command):
        """Each command in the first-run init sequence must be allowed."""
        _assert_allowed(command, "phase-recon.md first-run init sequence")

    def test_init_sequence_complete(self):
        """Run the full sequence and verify all commands pass.

        This catches ordering-dependent issues where individual commands
        pass but the sequence as a whole fails.
        """
        for i, command in enumerate(self.INIT_SEQUENCE):
            _assert_allowed(command, f"init sequence step {i + 1}/{len(self.INIT_SEQUENCE)}")


# ---------------------------------------------------------------------------
# Error message quality: deny messages must not contain parse artifacts
# ---------------------------------------------------------------------------

class TestDenyMessageQuality:
    """Error messages from blocked commands must be coherent and useful."""

    def test_blocked_reset_message_mentions_reset(self):
        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "sahjhan reset --confirm"},
            "cwd": "/tmp/fake-cwd",
        }
        output = _run_hook(event)
        reason = output["hookSpecificOutput"]["permissionDecisionReason"]
        assert "reset" in reason.lower(), "Deny message should mention the blocked subcommand"
        assert "Allowed subcommands:" in reason, "Deny message should list allowed alternatives"

    def test_blocked_unknown_message_mentions_subcmd(self):
        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "sahjhan frobnicate"},
            "cwd": "/tmp/fake-cwd",
        }
        output = _run_hook(event)
        reason = output["hookSpecificOutput"]["permissionDecisionReason"]
        assert "frobnicate" in reason, "Deny message should mention the typed subcommand"

    def test_deny_message_no_redirect_fragments(self):
        """Blocked commands with redirects must not have fragments in the message.

        Regression: 'sahjhan reset 2>&1' was producing 'sahjhan 2' in the
        error message because the redirect fragment leaked into the parser.
        """
        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "sahjhan reset --confirm 2>&1"},
            "cwd": "/tmp/fake-cwd",
        }
        output = _run_hook(event)
        reason = output["hookSpecificOutput"]["permissionDecisionReason"]
        # The message should mention "reset", not "2" or redirect artifacts
        assert "reset" in reason.lower(), (
            f"Deny message contains redirect artifact instead of subcommand: {reason}"
        )
        assert "'sahjhan 2'" not in reason, (
            f"Deny message contains redirect fragment: {reason}"
        )


# ---------------------------------------------------------------------------
# Pre-release contract gate: run scripts/contract_gate.py as a test
# Catches drift between skill instructions and hook enforcement.
# ---------------------------------------------------------------------------

@pytest.mark.slow
class TestContractGate:
    """Run the contract gate script and verify it passes."""

    def test_contract_gate_passes(self):
        """The contract gate script must exit 0 (all commands match)."""
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        gate_script = os.path.join(repo_root, "scripts", "contract_gate.py")
        result = subprocess.run(
            [sys.executable, gate_script],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=repo_root,
        )
        assert result.returncode == 0, (
            f"Contract gate FAILED:\n{result.stdout}\n{result.stderr}"
        )


# ---------------------------------------------------------------------------
# Issue #55 regression: runbook-style reference files must pass --config-dir.
#
# Background: the skill's SKILL.md has a disclaimer (line ~81) that examples
# are brief and --config-dir must always be included. Runbook-style phase
# and step files are different — they are consumed literally by agents
# walking through a phase, often without re-reading SKILL.md first. Missing
# --config-dir in a runbook command causes silent sahjhan failures when
# enforcement/ lives in the plugin cache (the normal installed case).
#
# Commit d7a4244 fixed phase-recon.md but the other phase/step files were
# left untouched. This test catches regressions across all of them.
# ---------------------------------------------------------------------------

_SKILLS_ROOT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "skills", "holtz", "references",
)

# Files that must have --config-dir on every executable sahjhan command.
# SKILL.md is NOT in this list because its examples are documented as brief.
_RUNBOOK_FILES = (
    "phase-recon.md",
    "phase-audit.md",
    "phase-convergence.md",
    "phase-fix-loop.md",
    "phase-merge.md",
    "phase-finalize.md",
    "step-10-fix-loop.md",
    "fixer-brief.md",
    "window-handoff.md",
)


def _extract_runbook_sahjhan_lines(md_path: str) -> list[tuple[int, str]]:
    """Extract executable sahjhan command lines from a runbook markdown file.

    Matches patterns Claude executes literally:
    1. Lines inside fenced code blocks (```...```) that start a sahjhan
       invocation.
    2. Inline prose instructions where a backticked sahjhan command is
       flagged as imperative by its surrounding syntax. Imperative markers:
       - "Run `sahjhan ...`" / "run: `sahjhan ...`"
       - "Record `sahjhan ...`" / "Record: `sahjhan ...`" / "**Record:**"
       - "record findings via `sahjhan ...`" / "e.g., `sahjhan ...`"
       - Numbered list item: "1. `sahjhan ...`"
       - Lone-line backticked command (line contains only the command)

    Excludes:
    - Dot/graphviz label strings (`label="sahjhan ..."`) — diagrams,
      not executable instructions.
    - Shell comments (lines starting with `#`) inside fences.
    - Line continuations that aren't the first line of a command.
    - Descriptive inline backticks like "``sahjhan init`` must run
      before ``daemon start``" where the agent isn't told to execute
      the command. The imperative markers above distinguish instructions
      from descriptions.
    """
    with open(md_path, encoding="utf-8") as f:
        lines = f.readlines()

    results: list[tuple[int, str]] = []
    seen_on_line: set[tuple[int, str]] = set()
    in_fence = False
    prev_was_continuation = False

    fenced_cmd_re = re.compile(r"(?:^|\s|nohup\s+)sahjhan\s")
    # Imperative-context patterns outside fences. Each captures the
    # backticked sahjhan command that follows the imperative signal.
    # `\b[Rr]ecord\b` does NOT match "records"/"recorded" (no word
    # boundary between 'd' and the following letter), so present-tense
    # descriptive prose like "records a `context_reset` event" is
    # correctly ignored.
    prose_patterns = (
        re.compile(r"\b[Rr]un:?\s+`(sahjhan\s[^`]+)`"),
        re.compile(r"\b[Rr]ecord\b[^`\n]{0,60}`(sahjhan\s[^`]+)`"),
        re.compile(r"\be\.g\.,?\s+`(sahjhan\s[^`]+)`"),
        re.compile(r"^\s*\d+\.\s+`(sahjhan\s[^`]+)`"),
        re.compile(r"^\s*`(sahjhan\s[^`]+)`\s*$"),
    )

    for i, raw in enumerate(lines, 1):
        stripped = raw.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            prev_was_continuation = False
            continue

        if in_fence:
            if stripped.startswith("#"):
                prev_was_continuation = stripped.endswith("\\")
                continue
            if prev_was_continuation:
                prev_was_continuation = stripped.endswith("\\")
                continue
            if fenced_cmd_re.search(stripped):
                # Skip graphviz labels: `recover [label="sahjhan status..."]`
                if 'label="sahjhan' in stripped or "label='sahjhan" in stripped:
                    prev_was_continuation = stripped.endswith("\\")
                    continue
                results.append((i, stripped))
            prev_was_continuation = stripped.endswith("\\")
            continue

        # Outside fences: flag imperative-context backticks, not descriptive.
        for pat in prose_patterns:
            for match in pat.finditer(raw):
                cmd = match.group(1).strip()
                key = (i, cmd)
                if key in seen_on_line:
                    continue
                seen_on_line.add(key)
                results.append((i, cmd))

    return results


def _needs_config_dir(cmd: str) -> bool:
    """A sahjhan command needs --config-dir unless it's a no-op like --help/--version."""
    tokens = cmd.split()
    # Strip nohup prefix
    if tokens and tokens[0] == "nohup":
        tokens = tokens[1:]
    # Skip env prefix
    while tokens and "=" in tokens[0] and not tokens[0].startswith("-"):
        tokens = tokens[1:]
    if tokens and tokens[0] == "env":
        tokens = tokens[1:]
        while tokens and "=" in tokens[0] and not tokens[0].startswith("-"):
            tokens = tokens[1:]
    if not tokens or tokens[0] != "sahjhan":
        return False
    rest = tokens[1:]
    # Help/version flags don't touch config at all.
    return not (rest and rest[0] in {"--help", "-h", "--version"})


class TestRunbookConfigDirRequired:
    """Every executable sahjhan command in a runbook file must include --config-dir.

    Regression for issue #55: commit d7a4244 fixed phase-recon.md but left
    phase-merge.md, phase-finalize.md, and step-10-fix-loop.md with bare
    sahjhan commands that silently fail in the plugin-installed case.
    """

    @pytest.mark.parametrize("filename", _RUNBOOK_FILES)
    def test_runbook_commands_include_config_dir(self, filename):
        md_path = os.path.join(_SKILLS_ROOT, filename)
        if not os.path.isfile(md_path):
            pytest.skip(f"{filename} not present in this tree")
        lines = _extract_runbook_sahjhan_lines(md_path)
        offenders = [
            (line_no, cmd)
            for line_no, cmd in lines
            if _needs_config_dir(cmd) and "--config-dir" not in cmd
        ]
        assert not offenders, (
            f"{filename}: executable sahjhan commands missing --config-dir. "
            f"Plugin-installed sahjhan fails without it. Fix with "
            f"`--config-dir \"$CLAUDE_PLUGIN_ROOT/enforcement\"`.\n"
            + "\n".join(f"  line {n}: {c}" for n, c in offenders)
        )
