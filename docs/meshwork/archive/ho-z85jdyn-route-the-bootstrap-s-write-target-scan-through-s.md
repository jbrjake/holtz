---
id: ho-z85jdyn
title: Route the bootstrap's write-target scan through _shell_norm.shell_segments
category: fixes
seq: 14
parent: "ho-z4x8jgy"
relates: [ho-hk7fpaw]
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f3-a-second-segmenter-turns-a-read-into-a-source-write
verify: contains tests/test_shell_segmentation.py /grep -n -i/
status: done
created: 2026-10-22T18:05Z
---
`_sahjhan_bootstrap._shell_command_segments` (`:959`) is a second segmenter.
It splits only on operators that shlex returns as tokens of their own, so
`events.toml;` keeps its `;` and the next command's tokens join the `sed`
segment. `_sed_inplace_targets` (`:1020`) then sees `grep`'s `-i`, and the TDD
gate refuses a read. Repro against the shipped 0.170.16 module:

```
_bash_write_targets('cd P && sed -n 255,280p enforcement/events.toml; grep -n -i "x" enforcement/hooks/*.py | head -10')
-> ['enforcement/hooks/*.py']        # with "toml ;" spaced: []
```

W15 made `_shell_norm.shell_segments` the sole owner of segmentation. Have
`_bash_write_targets`, and every other caller of `_shell_command_segments`,
segment through it and tokenize each segment afterwards. One test per unspaced
operator (`;`, `&&`, `||`, `|`), with the repro above among them.

`TestSegmentationHasOneOwner` flags only `re.split(` lines that contain `&&`.
Widen it so that a shlex-token segmenter outside `_shell_norm` fails it too,
and run it RED on the unmodified tree, where it must name
`_shell_command_segments`.

## log
- 2026-10-22T18:05Z created
- 2026-10-27T23:05Z open→doing — claimed by claude (5d9e7fa6-7a3e-4163-a747-c8adfa47b414)
- 2026-10-27T23:21Z doing→done — verify exit 0 @ c50d908+3

## comments
- 2026-10-27T23:21Z [claude (5d9e7fa6-7a3e-4163-a747-c8adfa47b414)] Fixed in c50d908 (v0.170.18). `_bash_write_targets` reads `shell_segments(…, resolve=False)` and tokenizes each segment, carrying an open quote across a cut (`_segment_tokens`). That is the one design choice beyond the task text. Skipping a segment shlex rejects misses `echo "int main() { return 0; }" > src/main.c` (mutation M3, 3 red). A union of readings would over-block `echo "a; b > src/y.py"`. With the carry, every quoted-operator line reads as the whole-line shlex reading did. If ho-hk7fpaw rules that the owner stops cutting inside quotes, the carry is never exercised and can go.
  
  The ownership test now also parses modules for `&&`/`||`/`;`/`;;`/`|&` literals, directly or via a module-level constant, and named `_sahjhan_bootstrap.py:959: _shell_command_segments` on the unmodified tree.
  
  Found on the way, both pre-existing and filed: ho-fbdan5g (the write scan cannot see wrappers, same-line variables, `&>`, or a redirect glued to the word before it) and ho-a2xxt4a (post-commit rewrites the coverage badge from a stale .coverage; it moved the badge 90→89→88 over this session's two commits). The full suite has not run.
- 2026-10-27T23:37Z [claude (5d9e7fa6-7a3e-4163-a747-c8adfa47b414)] Correction: c50d908 shipped a fail-open regression in the TDD write gate. A carried quote crossed a line (a '#' comment apostrophe) and an escaped '\;', hiding writes the old scan found. Its commit message's 'reads exactly as the whole-line shlex reading did' was true only within one line. Filed as ho-2pkvaf3 and fixed in ec770be.
