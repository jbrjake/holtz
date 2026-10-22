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
status: open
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
