---
id: ho-rf7a7cg
title: Name the user's escape in the daemon-stop denial the way the Stop hook names it
status: done
category: fixes
labels: [owner-call]
discovered-from: ho-9yqaepa
relates: [ho-9yqaepa]
verify: "lacks enforcement/hooks/_sahjhan_bootstrap.py /only the user can run it: ! sahjhan daemon stop/"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f7-the-stop-hook-makes-the-orchestrator-busy-wait
seq: 128
created: 2026-11-18T16:32Z
---

`_sahjhan_bootstrap.py`'s mid-audit denial of `sahjhan daemon stop` ends
"until then only the user can run it: ! sahjhan daemon stop". That is the
escape the Stop hook named before 2e51163, where ho-gd2avc6's decision moved
it to `holtz-stop`. Nobody has run a `!` line that signals the daemon under
the sandbox (`cmd_daemon_stop` sends SIGTERM by pid; postmortem "Not
verified", F7), while `holtz-stop` runs outside the sandbox from
`UserPromptSubmit`, stops the daemon and clears `daemon-init-pid`.

Open: name `holtz-stop` here too, or establish that the `!` line works and
keep it. ho-gd2avc6 decided this for the Stop hook's block only.

## log
- 2026-11-18T16:32Z created
- 2026-11-18T17:59Z open→doing — claimed by claude (782879fb-9218-4316-8a1f-8ab93bc429b9)
- 2026-11-18T18:04Z doing→done — verify exit 0 @ c0d5207+2

## comments
- 2026-11-18T17:59Z [claude (782879fb-9218-4316-8a1f-8ab93bc429b9)] Owner ruled 2026-11-18 (session 782879fb, AskUserQuestion): "Name holtz-stop" — the daemon-stop denial names holtz-stop the way the Stop hook does.
