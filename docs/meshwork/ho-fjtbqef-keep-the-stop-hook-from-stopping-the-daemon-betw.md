---
id: ho-fjtbqef
title: Keep the Stop hook from stopping the daemon between holtz-start and run_start
category: fixes
parent: "ho-9sszgx6"
seq: 50
verify: contains tests/test_stop_hook.py /def test_[a-z0-9_]*between_holtz_start_and_run_start/
docs: [skills/holtz/references/phase-recon.md#run-initialization, docs/ARCHITECTURE.md#enforcement-hooks]
status: open
created: 2026-12-08T04:19Z
---

`stop_hook.py` runs `sahjhan daemon stop` (`_try_stop_daemon`) on every turn
end whose state is in `DAEMON_CLEANUP_STATES = {"idle", "finalized", ""}`
(`enforcement/hooks/_common.py:61`), in the enforcement-cache branch and the
`status-cache.json` fallback. From `holtz-start` until `run_start` the audit is
`idle`, so any turn ending in that window kills the daemon `holtz-start` just
started: the stop `phase-recon.md` orders when the boundary check is not
`confined`, a question to the user, an interrupted turn. The next prompt or
tool call finds `daemon-init-pid` dead and writes `terminated`, which refuses
every tool call with "session key lost" though no run exists.

Evidence, session ed6e1399:
- 03:39:15 `holtz-start` started daemon 46626; `status-cache.json` says
  `current_state: idle`, `last_updated` 03:39:15.
- 03:39:33 `boundary_check.py` printed `exposed`; the agent stopped as told.
- 03:39:48 the turn ended; Stop hook 203 ms (62 ms at the 03:37:05 turn end,
  before any daemon existed).
- 03:40:08 `primer.py` wrote `terminated`: `reason: daemon_pid_dead`,
  `init_pid: 46626`, `detected_by: primer`. The daemon log has no idle-timeout
  line.

Observed directly in session e7cd15c1: daemon 47480 alive, turn end at
04:14:06 (Stop hook 183 ms, through the `terminated` fast path, which also
calls `_try_stop_daemon`), then no daemon process.

Not verified: that the 03:39:48 stop came from `_try_stop_daemon`; read from
the code path and timing, as the Stop hook logs nothing.

Open: which `idle` turn ends should still clean up. Ask before choosing if
the transitions do not settle it.

Done when `tests/test_stop_hook.py` holds a test whose name carries
`between_holtz_start_and_run_start` that drives the Stop hook by subprocess
against a live daemon after `holtz-start` and before `run_start`, and finds
the daemon alive afterwards.

## log
- 2026-12-08T04:19Z created
