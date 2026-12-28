---
id: ho-9sszgx6
title: Fix what stopped tqdm run 2 at Step 0
category: functional
seq: 40
verify: children done
docs:
  - skills/holtz/references/phase-recon.md#confirm-the-boundary-before-anything-else
discovered-from: ho-nkq5p22
relates: [ho-nkq5p22]
status: done
created: 2026-12-08T04:19Z
parent: ho-btsj8aa
---
tqdm run 2 (holtz 0.170.51, Claude Code 2.1.339, macOS) stopped at Step 0
twice before reaching `run_start`: first `BOUNDARY: exposed` after a
`holtz-start` that reported success, then `AUDIT TERMINATED: daemon died —
session key lost` on every tool call, though no run had started.

What got it going: `holtz-stop`, `holtz-start`, quit and restart Claude Code,
`/holtz:holtz`. Owner, 2026-12-07, in session, verbatim: "that seems to be
working".

One child per defect. Times below are UTC, 2026-12-08, from the tqdm
transcripts under `~/.claude/projects/-Users-jonr-Documents-3rd-party-code-tqdm/`
(sessions ed6e1399 and e7cd15c1) and the files in
`docs/holtz/.sahjhan/` of that checkout.

## log
- 2026-12-08T04:19Z created
- 2026-12-26T01:22Z open→done — verify exit 0 @ b6dd205+15
