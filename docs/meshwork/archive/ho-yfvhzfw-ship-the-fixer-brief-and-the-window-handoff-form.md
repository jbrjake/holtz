---
id: ho-yfvhzfw
title: Ship the fixer brief and the window handoff format
category: fixes
parent: ho-epbm8fs
seq: 64
needs: [ho-1kdcekx, ho-z0nkgd6, ho-cft30p1]
verify: "all(exists skills/holtz/references/fixer-brief.md, exists skills/holtz/references/window-handoff.md)"
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f25-the-run-had-to-invent-its-own-fixer-brief-and-handoff
status: done
created: 2026-12-23T18:06Z
---
tqdm run 2 wrote its own fixer protocol, five handoff files and four private
notes, reread about 100,000 characters at each `/clear`, and kept some rules that
cost time. None of it reaches the next project.

Ship a brief a fixer is pointed at, and a short handoff with fixed headings: next
lens, agents in flight, id blocks in use, decisions. History goes elsewhere. Start
from `docs/holtz/fix-protocol.md` and `window-handoff-5.md` in the tqdm checkout,
and drop what the other children make unnecessary.

Open, the owner's call: whether the handoff is a file the agent writes or
something the ledger renders.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T23:08Z open→doing — claimed by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-24T23:08Z doing→done — verify exit 0 @ c0e20c6+21

## comments
- 2026-12-24T22:19Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] RULED (Jon, 2026-12-24, in session). Asked whether the handoff between windows is written by the agent or rendered from the ledger, with the suggestion of rendering it plus one short free-text field for decisions. His word: 'rendered.'
- 2026-12-24T23:08Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] Built. HANDOFF.md renders at every transition from the ledger; 'event decision' is the one-line free text, 300 characters at most, last fifteen shown. Rendered over run 2's whole ledger it is 625 characters; the five files run 2 wrote by hand were 17,871 to 39,893. fixer-brief.md is the only copy of a fixer's steps 0 to 10, moved out of phase-fix-loop.md. From run 2's own protocol it takes: put a test beside its neighbours, not at the end of the file. Left out: that protocol's rule to resolve add-only conflicts by keeping both sides, which phase-fix-loop.md's 'abort and return' contradicts.
