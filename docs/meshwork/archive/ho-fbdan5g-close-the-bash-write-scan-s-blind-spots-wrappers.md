---
id: ho-fbdan5g
title: "Close the bash write scan's blind spots: wrappers, same-line variables, &> and a glued >"
status: done
category: fixes
discovered-from: ho-z85jdyn
verify: "all(contains tests/test_bash_source_write_gate.py /bash -c/, contains tests/test_bash_source_write_gate.py /&>src/, contains tests/test_bash_source_write_gate.py /x>src/)"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f3-a-second-segmenter-turns-a-read-into-a-source-write
seq: 35
created: 2026-10-27T23:18Z
---

Found while doing ho-z85jdyn. Every line below writes `src/a.py`, and
`_sahjhan_bootstrap._bash_write_targets` returns `[]` for each of them, so the
#71 TDD gate never sees the write. Checked in-process against the tree at
ho-z85jdyn's commit:

```
bash -c "echo x > src/a.py"   -> []
eval "cat > src/a.py"         -> []
F=src/a.py; echo x > $F       -> []
echo x &>src/a.py             -> []
echo x>src/a.py               -> []
echo x > src/a.py             -> ['src/a.py']   # control
```

None of these come from ho-z85jdyn. The segmenter it replaced read each line
the same way. There are three causes:

- **Indirection.** `_check_bash_write` runs `resolve_indirection` before it
  segments. `_bash_write_targets` calls `shell_segments(…, resolve=False)` on
  the raw command, so wrappers and same-line variables stay opaque. `$F` is
  then dropped as a shell expansion.
- **`&>` / `&>>`.** `_redirect_targets` recognises `>`, `>>`, and the combined
  form `^(\d*)(>>?)(?!&)(.+)$`. A token that starts with `&>` matches none of
  them.
- **A redirect glued to the word before it.** shlex keeps `x>src/a.py` as one
  token, and the combined form needs the token to *start* with the fd digits
  or `>`. `_REDIRECT_COMBINED_RE`'s comment excludes `word>file` on purpose
  (so `a->b` is not a redirect). Telling the two apart has to keep that
  exclusion.

Shape: parser tests in `tests/test_bash_source_write_gate.py`
(`TestWriteTargetsDetected`), one per line above, RED first. The
`TestWriteTargetsNotOverBlocked` cases, `a->b.py` among them, must stay green
throughout.

## log
- 2026-10-27T23:18Z created
- 2026-11-17T22:01Z open→doing — claimed by claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)
- 2026-11-17T22:11Z doing→done — verify exit 0 @ b34f6ba+2

## comments
- 2026-10-27T23:37Z [claude (5d9e7fa6-7a3e-4163-a747-c8adfa47b414)] One more blind spot, equal before and after ec770be: shlex and bash disagree on $'…' (ANSI-C quoting) and on quotes nested inside $(…). So echo $'a\'b'; sed -i s/a/b/ src/x.py yields []. Any fix that keys on shlex's quote state inherits this.
- 2026-11-17T21:59Z [claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)] From ho-wn1ejgh (a72776f): the write scan's words come from _shell_norm.shell_words now, so the $'…' blind spot in this task's comment is closed (echo $'a\'b'; sed -i … src/x.py yields src/x.py; tested). The three causes in the body are untouched: _bash_write_targets still segments with resolve=False, &> is not read, and x>src/a.py stays one word with the a->b exclusion.
- 2026-11-17T22:11Z [claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)] Closed by b34f6ba. All six body lines plus &>> are found (TestWriteTargetsDetected.test_a_write_bash_runs_however_it_is_spelled, RED on a72776f); echo a->b.py still names no target. Differential vs a72776f over 3,432 bash-run lines: 780 real writes missed before, 0 after; 0 decoys either side. Filed from it: ho-b93fham (tee/sed -i targets across redirections).
