---
id: ho-e7twdah
title: Rule on the noclobber redirect splitting on its pipe
category: rulings
labels: [owner-call]
seq: 200
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w15--item-30-a-single--and-evalvar-indirection-bypass-every-command-keyed-guard
status: done
created: 2026-10-20T19:35Z
verify: contains docs/meshwork/ho-e7twdah-rule-on-the-noclobber-redirect-splitting-on-its-p.md /^- 2026-\d\d-\d\d owner ruled/
---
Left by W15, not a W15 gap. `>|` (noclobber override) splits on its `|`:
`foo >| bar` becomes `foo >` and `bar`. Measured identical before and after
W15. It is the same defect class as the `&` W15 fixed, and wants its own unit
rather than a silent widening of a closed one.

Closes on a dated line the owner appends to this file.

- 2026-11-17 owner ruled: "i don't care, whatever makes sense." (session `6c8e018e`, asked
  after a72776f). Taken as: `>|` is the redirection bash reads, so it does not split — as
  a72776f already reads it — and the protected-path guard reads its target too (ho-js2bhr9).

## log
- 2026-10-20T19:35Z created
- 2026-11-17T22:38Z open→done — verify exit 0 @ 7fa5292+4

## comments
- 2026-11-17T21:59Z [claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)] Input from ho-wn1ejgh (a72776f), which builds ho-hk7fpaw's 'bash-exact' ruling: shell_segments no longer splits >| (foo >| bar is one segment, as bash reads it), and the TDD write scan reads >| as a redirect (otherwise the unsplit >| gave it a target named '|'). Not changed: _check_bash_write's protected-path redirect check takes the word after '>' as the target, so date >| enforcement/x was not blocked before a72776f and is not blocked after it. This task still closes only on the owner's dated line.
