---
id: ho-wn1ejgh
title: "Make shell_segments read a Bash line as bash does, and retire the TDD scan's quote carry"
status: done
category: fixes
discovered-from: ho-hk7fpaw
relates: [ho-1cgn9je]
verify: "all(contains tests/test_shell_segmentation.py /class TestTheShellIsTheOracle/, lacks enforcement/hooks/_sahjhan_bootstrap.py /open_quote/)"
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w15--item-30-a-single--and-evalvar-indirection-bypass-every-command-keyed-guard
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f3-a-second-segmenter-turns-a-read-into-a-source-write
seq: 34
created: 2026-11-17T21:13Z
---

Builds ho-hk7fpaw's ruling. The owner, 2026-11-02 sitting (session
`e432dce2`, AskUserQuestion), chose the option put as: "Make it quote-aware —
One bash-exact segmenter in `_shell_norm`, with tests for $'…' and nested
$(…); fixes the false refusals, retires the TDD scan's open-quote carry."

`_shell_norm.shell_segments` splits with one regex, `_SEGMENT_RE`, at every
`&&`, `||`, `;`, `|`, `&` and newline, quoted or not. The false refusals it
causes, reproduced against the tree at `d61b47e` from a target-project cwd:

```
sed 's|python probes/7a/|x|' notes.md      -> "unreadable out-of-tree script 'probes/7a/'"
git commit -m "a & b"                      -> ['git commit -m "a', 'b"']
sahjhan daemon start --config-dir "a & b"  -> _is_recovery_command False
```

What bash-exact has to cover, because a quote reader that is not bash's can
be steered past a real command (ho-1cgn9je's example,
`echo "$(echo "'")"; python3 /tmp/x.py`):

- `'…'`, `"…"`, `$'…'` (ANSI-C, `\'` escapes), `$"…"`, backslash escapes
  and `\`-newline continuation.
- `#` comments, which hide a quote character from bash.
- Heredoc bodies, which hide a quote character from bash. The bodies stay
  visible to the guards, split as today: `bash <<'EOF'` with
  `rm -rf enforcement/hooks` in its body is refused today only because the body
  lines are segments.
- The commands inside `$(…)`, backticks, `<(…)`/`>(…)`, subshells, groups,
  `if`/`while`/`for`/`case` bodies, and the expansions of an unquoted
  heredoc body. Each one yields its commands as segments. A reader that kept
  `$(a; b)` opaque would stop reading the `b` that today's split exposes.
- `[[ … ]]`, `(( … ))` and `for (( … ))`, whose `&&`, `;` and `<` are not
  separators.

Input this reader cannot finish (an unterminated quote or substitution) falls
back to today's split from the command where reading stopped. Bash runs
nothing from that point either, so the fallback reads more, never less.

Second half: `_sahjhan_bootstrap._segment_tokens` carries an open quote from
one segment to the next because the owner cuts inside quotes. Once segments
are quote-whole the carry is dead; the TDD write scan reads its words through
the owner's quote reader, and its heredoc stripping through the owner's
heredoc reader, rather than shlex's and `_strip_heredoc_bodies`'s.

Evidence: a test that runs the corpus through real bash, with every command a
marker on PATH that logs its own name, and compares what ran with what was
segmented. Every command that ran must be a segment (the security direction),
and, outside heredoc bodies, nothing else may be (the false-refusal direction).
The same harness run against the old segmenter is the positive control.

Closes when the oracle test is in and the carry is gone.

## log
- 2026-11-17T21:13Z created
- 2026-11-17T21:13Z open→doing — claimed by claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)
- 2026-11-17T21:59Z doing→done — verify exit 0 @ a72776f

## comments
- 2026-11-17T21:59Z [claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)] Landed in a72776f. The oracle (TestTheShellIsTheOracle) runs 81 exact + 9 covered lines under real bash; 41 exact and 2 covered fail on the parent's reader. Write-scan differential vs the parent over 2,070 bash-run lines: parent missed 603 real writes and named a decoy 90 times, this tree 0 and 0. Not yet run: the full suite, CI (nothing pushed), and the oracle under bash 5 (it ran on macOS /bin/bash 3.2).
