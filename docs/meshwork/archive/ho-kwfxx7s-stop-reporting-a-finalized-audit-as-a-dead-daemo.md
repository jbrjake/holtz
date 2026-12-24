---
id: ho-kwfxx7s
title: Stop reporting a finalized audit as a dead daemon
category: fixes
seq: 58
parent: ho-mprnsxf
relates: [ho-qen8mje, ho-fjtbqef]
docs: [docs/ARCHITECTURE.md#enforcement-hooks, skills/holtz/references/phase-finalize.md#step-20-finalize]
verify: contains tests/test_daemon_lifecycle.py /def test_[a-z0-9_]*finalized/
status: done
created: 2026-12-23T15:55Z
---
`protocol_tracker.py:396` stops the daemon when the state is `finalized`.
`daemon-init-pid` still names it, and every hook that finds that PID dead
writes the `terminated` marker without asking whether the run had finished.
Bash, Edit and Write are then refused with "The audit cannot be completed ...
Disable the plugin", after an audit that completed.

GitHub #91 names `_daemon_lifecycle.py`. Three more hooks write the marker on
the same test: `primer.py:170`, `session_start.py:186` and `stop_hook.py:145`.
By the code, the Stop hook marks every finalized audit at the end of the turn
that finalized it, whether or not another tool ran. A fix in
`_daemon_lifecycle.py` alone leaves the other three.

What clears it is `holtz-stop` (`sandbox_control.py`, `_clear_audit_markers`).
Step 20 tells the agent to ask for that as its last words, but no refusal
message mentions it.

ho-qen8mje and ho-fjtbqef are the same marker written wrongly at the other end
of a run, before `run_start`; look at the three together before fixing one.
`_clear_audit_markers` exists because `holtz-stop` had this same defect, by its
docstring: a deliberate stop that leaves `daemon-init-pid` behind reads as a
crash. With that file gone, none of the four hooks writes the marker. The stop
after `finalized` does not remove it, and neither does the Stop hook's
`_try_stop_daemon`.

Done when `tests/test_daemon_lifecycle.py` holds a test whose name carries
`finalized` that drives all four hooks by subprocess on a finalized audit with
a dead init PID, and finds no `terminated` marker and no refusal. A daemon that
dies mid-run must still be reported.

## log
- 2026-12-23T15:55Z created
- 2026-12-24T15:08Z open→doing — claimed by claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)
- 2026-12-24T15:20Z doing→done — verify exit 0 @ f3d408e+23

## comments
- 2026-12-24T15:20Z [claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)] All four hooks ask _common.lost_run_pid. A dead daemon in idle or finalized cost no run and is not marked; one that dies mid-run still is. A project already carrying a false terminated marker still needs holtz-stop once.
