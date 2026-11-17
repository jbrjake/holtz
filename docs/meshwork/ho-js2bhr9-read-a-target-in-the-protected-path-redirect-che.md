---
id: ho-js2bhr9
title: Read a >| target in the protected-path redirect check
status: open
category: fixes
discovered-from: ho-e7twdah
verify: contains tests/test_shell_segmentation.py /date >\| enforcement/
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w15--item-30-a-single--and-evalvar-indirection-bypass-every-command-keyed-guard
seq: 39
created: 2026-11-17T22:37Z
---

From ho-e7twdah's ruling (2026-11-17, "whatever makes sense"): `>|` is the
redirection bash reads, so every guard reads its target.

`_check_bash_write`'s protected-path redirect check finds each `>` in a
segment and takes the next word as the target. For `>|` that word is `|`, so
the write is not seen. Against `62f2169`, with the plugin root as cwd:

```
date >| enforcement/x      -> allowed
date > enforcement/x       -> refused (control)
```

Shape: a hook test (`TestARedirectIsNotASeparator`'s neighbour in
`tests/test_shell_segmentation.py` or `test_sahjhan_integration.py`'s
protected-path tests) that `>|` and `>|path` to a protected path are refused
and `>| /tmp/x` is not. RED first.

## log
- 2026-11-17T22:37Z created
