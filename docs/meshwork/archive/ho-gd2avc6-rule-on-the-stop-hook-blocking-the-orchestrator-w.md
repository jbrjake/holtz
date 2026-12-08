---
id: ho-gd2avc6
title: Rule on the Stop hook blocking the orchestrator while its background agents run
category: rulings
labels: [owner-call]
seq: 135
parent: "ho-z4x8jgy"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f7-the-stop-hook-makes-the-orchestrator-busy-wait
status: done
created: 2026-10-22T18:05Z
verify: contains docs/meshwork/ho-gd2avc6-rule-on-the-stop-hook-blocking-the-orchestrator-w.md /^- 2026-\d\d-\d\d owner ruled/
---
A candidate item, unruled. In recon the Stop hook blocked three turns ("Audit
is in state 'recon' which is not terminal"). Background-agent completions
arrive only once a turn ends, and the harness blocks a foreground `sleep`. So
the orchestrator polled with `python3 -c "time.sleep(5)"` loops: about 31
minutes between 22:17 and 22:57Z, and one loop was cut off at the 600 s Bash
cap. Should a turn be allowed to end while dispatched agents are outstanding,
and how would the hook know?

Also open: the block's escape names `! sahjhan daemon stop`, while the arming
banner names `holtz-stop`. Nobody has run a sandboxed `!` line that signals the
daemon (`cmd_daemon_stop` sends SIGTERM by pid), so whether it works is
unknown.

Closes on a dated line the owner appends to this file.

- 2026-11-17 owner ruled: delegated, "they seem like decisions you can make, some of them?" (session `6c8e018e`). Decided by the session: a turn may end while the orchestrator's background agents run, and the escape names holtz-stop; built as ho-9yqaepa.

## log
- 2026-10-22T18:05Z created
- 2026-11-17T23:28Z open→done — verify exit 0 @ 9ba246d+30
