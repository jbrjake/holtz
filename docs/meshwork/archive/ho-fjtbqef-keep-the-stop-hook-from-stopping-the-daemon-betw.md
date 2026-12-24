---
id: ho-fjtbqef
title: Keep the Stop hook from stopping the daemon between holtz-start and run_start
category: fixes
parent: "ho-9sszgx6"
seq: 50
verify: contains tests/test_stop_hook.py /def test_[a-z0-9_]*between_holtz_start_and_run_start/
docs: [skills/holtz/references/phase-recon.md#run-initialization, docs/ARCHITECTURE.md#enforcement-hooks]
status: done
created: 2026-12-08T04:19Z
relates: [ho-0188cpz]
---

`stop_hook.py` runs `sahjhan daemon stop` (`_try_stop_daemon`) on every turn
end whose state is in `DAEMON_CLEANUP_STATES = {"idle", "finalized", ""}`
(`enforcement/hooks/_common.py:61`), in the enforcement-cache branch and the
`status-cache.json` fallback. From `holtz-start` until `run_start` the audit is
`idle`, so any turn ending in that window kills the daemon `holtz-start` just
started, whatever the boundary check said: the stop `phase-recon.md` orders
when it is not `confined`, a question to the user, an interrupted turn. The
next prompt or tool call finds `daemon-init-pid` dead and writes `terminated`,
which refuses every tool call with "session key lost" though no run exists.

Reproduced, headless `claude -p` 2.1.339, the installed 0.170.51 loaded with
`--plugin-dir`, a scratch git repo: `holtz-start`, then a turn running
`boundary_check.py` printed `BOUNDARY: confined`; the turn ended; the next
turn's first Bash call got `PreToolUse:Bash hook error: AUDIT TERMINATED:
daemon died — session key lost`. Driver attached to ho-0188cpz.

tqdm, session ed6e1399: `holtz-start` 03:39:15 started daemon 46626
(`status-cache.json`: `idle`); 03:39:33 `exposed`, the agent stopped as told;
03:39:48 turn end, Stop hook 203 ms; 03:40:08 `primer.py` wrote `terminated`
(`init_pid: 46626`). Session e7cd15c1: daemon 47480 alive, turn end 04:14:06
through the `terminated` fast path (also `_try_stop_daemon`), then no daemon.
Run 2 went ahead because `run_start` came in the same turn as the check.

Open: which `idle` turn ends should still clean up. Ask before choosing if
the transitions do not settle it.

Done when `tests/test_stop_hook.py` holds a test whose name carries
`between_holtz_start_and_run_start` that drives the Stop hook by subprocess
against a live daemon after `holtz-start` and before `run_start`, and finds
the daemon alive afterwards.

## log
- 2026-12-08T04:19Z created
- 2026-12-24T15:08Z open→doing — claimed by claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)
- 2026-12-24T15:20Z doing→done — verify exit 0 @ f3d408e+22

## comments
- 2026-12-24T15:20Z [claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)] The transitions settle the open question: none enters idle, so no idle turn end cleans up. protocol_tracker.py stopped the daemon too, on the state alone: in a project with a finished audit the skill's first sahjhan status killed the daemon holtz-start had just raised, so a second audit could not start. Both hooks now ask _common.daemon_is_done: finalized, and armed before the run finished. test_idle_still_kills_daemon pinned the old rule and is now the finalized case.
