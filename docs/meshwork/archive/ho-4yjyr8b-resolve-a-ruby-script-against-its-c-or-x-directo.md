---
id: ho-4yjyr8b
title: Resolve a ruby script against its -C or -X directory in the script guard
status: done
category: fixes
discovered-from: ho-5pztkdr
verify: contains tests/test_sahjhan_integration.py /ruby -C /
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f4-the-script-guard-misreads-interpreter-flags
seq: 41
created: 2026-11-17T23:11Z
---

Found while doing ho-5pztkdr. ruby's `-C dir` and `-X dir` change directory
before the script is opened, so a relative script path names a file under
`dir`. `_script_path_from_command` returns the script word and
`_out_of_tree_script_block` resolves it against the shell's cwd. Measured on
ruby 2.6.10:

```
cd proj && ruby -C ../elsewhere x.rb    -> runs elsewhere/x.rb
cd proj && ruby -X ../elsewhere x.rb    -> runs elsewhere/x.rb
```

So with an in-tree `x.rb` in the audited project, the guard trusts it unread
while ruby runs `../elsewhere/x.rb`. No other interpreter in
`_SCRIPT_INTERPS` changes directory before reading its script.

Shape: in `TestOptionsThatTakeAnArgument`, a hostile `elsewhere/x.rb` run as
`ruby -C <elsewhere> x.rb` from a cwd holding an in-tree `x.rb` is blocked,
and the same with a harmless one is allowed. RED first.

## log
- 2026-11-17T23:11Z created
- 2026-11-17T23:15Z open→doing — claimed by claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)
- 2026-11-17T23:20Z doing→done — verify exit 0 @ 9fbeb24+1

## comments
- 2026-11-17T23:20Z [claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)] Closed by 9fbeb24: a relative ruby script is joined to its -C/-X directories in order.
