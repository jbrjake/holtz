---
id: ho-2pkvaf3
title: Stop the write scan's quote carry crossing a line or an escaped operator
status: done
category: fixes
discovered-from: ho-z85jdyn
verify: contains tests/test_shell_segmentation.py /Let's patch it/
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f3-a-second-segmenter-turns-a-read-into-a-source-write
seq: 12
created: 2026-10-27T23:28Z
---

c50d908 (ho-z85jdyn) carries an open shlex quote from one `shell_segments`
segment into the next. That carry hides two source writes the scan found
before c50d908. Measured against `_bash_write_targets` at c50d908^ and HEAD:

```
"# Let's patch it\nsed -i 's/a/b/' src/x.py"                 c50d908^: ['src/x.py']  HEAD: []
"find src -exec grep -l foo {} \; && sed -i 's/a/b/' src/x.py" c50d908^: ['src/x.py']  HEAD: []
"find src -exec grep -l foo {} \; > src/list.py"              c50d908^: ['src/list.py']  HEAD: [' src/list.py']
```

- A `#` comment's apostrophe is not a quote to bash. shlex reads it as one,
  and the carry runs it over every later line. The old scan tokenized each
  line on its own.
- The owner cuts at an escaped `\;`. The segment then ends in a lone
  backslash, which escapes the closing quote the carry tries after it.

So the TDD gate (#71) misses the write. c50d908's message says every
quoted-operator line reads as the whole-line shlex reading did. That holds
within one line and is false across a line or an escaped operator.

Fix: reset the carry at each line, and drop a segment's trailing lone
backslash before tokenizing. Tests: each line above, RED on HEAD, which the
pre-c50d908 scan passes.

## log
- 2026-10-27T23:28Z created
- 2026-10-27T23:28Z open→doing — claimed by claude (5d9e7fa6-7a3e-4163-a747-c8adfa47b414)
- 2026-10-27T23:37Z doing→done — verify exit 0 @ ec770be+2

## comments
- 2026-10-27T23:37Z [claude (5d9e7fa6-7a3e-4163-a747-c8adfa47b414)] Fixed in ec770be (v0.170.19): each line starts unquoted, and a trailing lone backslash is dropped. Differential over 3,888 generated commands against the pre-c50d908 scan: 0 real targets lost, 606 gained. The same check against c50d908 found 374 lost.
