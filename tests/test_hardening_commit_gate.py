"""A hardening commit made in `fix_loop` is refused a second one, and can get out.

The commit gate refuses `git commit` in `fix_loop` while the caller has a commit
the ledger does not know. For a fix, `transition fix_commit` registers it. That
transition refuses a `fault_injected` finding, so an agent that hardened one had
no way out: tqdm run 2's hardening agents delivered patch files instead of
commits. `hardening_batch.py --record` is what registers a hardening commit.

The command is read out of the refusal and run as printed. A test that typed the
command itself would pass on a refusal that names a different one.
"""
from __future__ import annotations

import re
import subprocess

import pytest

pytestmark = pytest.mark.hook_e2e

AGENT = "agent-a"


def _file(actors, finding_id, location, reachability="fault_injected"):
    actors.sahjhan(
        "event", "finding", "--field", f"id={finding_id}", "--field", "severity=LOW",
        "--field", "category=bug/logic", "--field", f"location={location}",
        "--field", "perspective=component", "--field", f"reachability={reachability}",
        "--field", "description=x", "--field", "project=t", "--field", "run=1",
        "--field", "auditor=holtz", "--field", "phase=fix_loop", "--field", "step=10",
    )


def _refusal(actors, actor=AGENT):
    """What the gate tells ``actor`` about its next commit, or None if allowed."""
    output = actors.hook("commit_gate.py", {
        "tool_name": "Bash",
        "tool_input": {"command": 'git commit -m "harden(x): more"'},
        "agent_id": actor,
    }).get("hookSpecificOutput", {})
    if output.get("permissionDecision") != "deny":
        return None
    return output["permissionDecisionReason"]


def _run_printed_command(actors, reason, actor=AGENT):
    """Run the batch command as the refusal prints it, then its courier."""
    command = re.search(r"python3 \S*hardening_batch\.py --record --module \S+", reason)
    assert command, f"the refusal names no batch command: {reason}"
    result = subprocess.run(
        ["bash", "-c", command.group(0)], cwd=actors.project_root, env=actors.env(),
        capture_output=True, text=True, timeout=60,
    )
    courier = actors.hook("hardening_batch_courier.py", {
        "tool_name": "Bash",
        "tool_input": {"command": command.group(0)},
        "tool_response": {"exit_code": result.returncode, "stdout": result.stdout, "stderr": ""},
        "agent_id": actor,
    })
    return result, courier


@pytest.fixture
def actors(two_actors):
    two_actors.git_init()
    return two_actors


class TestTheRefusalNamesAWayOut:

    def test_the_printed_command_clears_the_block(self, actors):
        _file(actors, "BH-201", "pkg/a.py:3")
        commit = actors.real_commit(AGENT, "a.py", "harden(pkg): BH-201 survives a fault")
        reason = _refusal(actors)
        assert reason and commit in reason
        assert "fix_commit" not in reason, "it refuses a fault_injected finding"

        result, courier = _run_printed_command(actors, reason)

        assert result.returncode == 0, result.stderr
        assert "NOT recorded" not in str(courier)
        assert _refusal(actors) is None

    def test_a_commit_covering_part_of_the_module_is_amended_first(self, actors):
        """The batch is one commit for the module, so the rest goes into it."""
        _file(actors, "BH-201", "pkg/a.py:3")
        _file(actors, "BH-202", "pkg/b.py:3")
        actors.real_commit(AGENT, "a.py", "harden(pkg): BH-201 survives a fault")
        reason = _refusal(actors)
        assert reason and "git commit --amend" in reason and "BH-202" in reason

        actors.git("commit", "--amend", "-m", "harden(pkg): BH-201, BH-202")
        result, _ = _run_printed_command(actors, reason)

        assert result.returncode == 0, result.stderr
        assert _refusal(actors) is None

    def test_a_commit_covering_the_module_is_not_told_to_amend(self, actors):
        _file(actors, "BH-201", "pkg/a.py:3")
        actors.real_commit(AGENT, "a.py", "harden(pkg): BH-201 survives a fault")
        assert "--amend" not in _refusal(actors)

    def test_a_fix_is_still_sent_to_fix_commit(self, actors):
        """The module has a fault_injected finding too, and it is not named."""
        _file(actors, "BH-202", "pkg/a.py:3")
        _file(actors, "BH-201", "pkg/a.py:3", reachability="user_reachable")
        actors.real_commit(AGENT, "a.py", "fix(pkg): BH-201")
        reason = _refusal(actors)
        assert "fix_commit BH-NNN" in reason
        assert "hardening_batch" not in reason


class TestWhatARecordDischarges:

    def test_a_refused_record_discharges_nothing(self, actors):
        _file(actors, "BH-201", "pkg/a.py:3")
        _file(actors, "BH-202", "pkg/b.py:3")
        actors.real_commit(AGENT, "a.py", "harden(pkg): BH-201")
        result, _ = _run_printed_command(actors, _refusal(actors))
        assert result.returncode != 0
        assert actors.charged_to(AGENT) == 1

    def test_a_sibling_keeps_its_own_charge(self, actors):
        _file(actors, "BH-201", "pkg/a.py:3")
        actors.real_commit("agent-b", "b.py", "fix(pkg): BH-101")
        actors.real_commit(AGENT, "a.py", "harden(pkg): BH-201")
        _run_printed_command(actors, _refusal(actors))
        assert actors.charges(AGENT, "agent-b") == {AGENT: None, "agent-b": 1}
