---
id: ho-b93fham
title: Step the write scan's tee and sed -i targets over redirections
status: done
category: fixes
discovered-from: ho-fbdan5g
verify: contains tests/test_bash_source_write_gate.py /src\/a\.py 2>\/dev\/null/
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f3-a-second-segmenter-turns-a-read-into-a-source-write
seq: 36
created: 2026-11-17T22:01Z
---

Found while doing ho-fbdan5g. `_tee_targets` returns every word after
`tee` that does not start with `-`, and `_sed_inplace_targets` returns the
last word. Neither steps over a redirection, so the TDD write scan (#71)
misses a real write and reports a file nobody writes. Against `a72776f`:

```
sed -i 's/a/b/' src/a.py 2>/dev/null   -> ['/dev/null', '2>/dev/null']   # src/a.py missed
tee src/a.py < /dev/null               -> ['src/a.py', '<', '/dev/null']
tee src/a.py >/dev/null                -> ['src/a.py', '>/dev/null']
```

The first is a write the gate never sees. In the others the scan resolves
`<` and `>/dev/null` against the project root as in-repo source paths, so
during a fix loop with no failing test recorded the line is refused as a
source write.

Shape: parser tests in `tests/test_bash_source_write_gate.py`, RED first;
each command's tee or sed target is the only target, and a redirection's
own target is reported only by `_redirect_targets`.

## log
- 2026-11-17T22:01Z created
- 2026-11-17T22:11Z open→doing — claimed by claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)
- 2026-11-17T22:17Z doing→done — verify exit 0 @ 62f2169

## comments
- 2026-11-17T22:17Z [claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)] Closed by 62f2169: tee and sed -i read _arguments(), the words left once each redirection and its operand are removed. Differential vs b34f6ba over 3,900 bash-run lines: 156 real writes missed before, 0 after.
