---
id: ho-ra3qe4q
title: Teach the out-of-tree script guard the interpreter options that take an argument
category: fixes
seq: 15
parent: "ho-z4x8jgy"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f4-the-script-guard-misreads-interpreter-flags
verify: contains tests/test_sahjhan_integration.py /-W ignore/
status: done
created: 2026-10-22T18:05Z
---
`_script_path_from_command` (`_sahjhan_bootstrap.py:163-173`) steps over every
option as a single token. Repro against the shipped module:

```
python -W ignore probes/p18.py          -> 'ignore'
python -X importtime -c "import tqdm"   -> 'importtime'   (never reaches -c)
python3 -u x.py                         -> 'x.py'
```

Options that take an argument must consume it: Python's `-W`, `-X` and
`--check-hash-based-pycs`, and bash's `-o`, `-O` and `+O`. Three more cases
from the same run, each with its own test:

- `_expand_script_path` expands `$TMPDIR` from the hook's environment. The run
  had `$TMPDIR/el.py` resolved to `/var/folders/8b/…/T//el.py`, while the
  sandboxed shell's `$TMPDIR` is `/tmp/claude-501/…`. The hook's value is not
  the shell's; decide whether such a path blocks or skips.
- Quoted text inside `sed 's|python probes/7a/…|'` was read as an invocation
  of `probes/7a/`.
- Of the run's 25 blocks, most were a script created and run in one command.
  The guard cannot read a file that does not exist yet, and blocking it is
  correct, but the message should name the way through: write the script
  first, then run it in its own call.

The guard's existing tests are in `tests/test_sahjhan_integration.py`.

## log
- 2026-10-22T18:05Z created
- 2026-10-27T23:22Z open→doing — claimed by claude (5d9e7fa6-7a3e-4163-a747-c8adfa47b414)
- 2026-10-27T23:51Z doing→done — verify exit 0 @ 023a9c2+2

## comments
- 2026-10-27T23:51Z [claude (5d9e7fa6-7a3e-4163-a747-c8adfa47b414)] Fixed in 023a9c2 (v0.170.20): python -W/-X/--check-hash-based-pycs, and bash/sh -o/-O/+o/+O/--init-file/--rcfile with + as an option start; clusters handled. The misreading was also a bypass: an in-tree option argument vouched for a hostile script. The unreadable-script refusal names the way through (write in one call, run in the next) and the shell-variable cause (decided: $TMPDIR still blocks). Part 3, the quoted sed, is split out as ho-1cgn9je, which needs ruling ho-hk7fpaw: skipping 'quoted' segments on shlex's reading is a bypass. ruby/node are split out as ho-5pztkdr (same bypass, checked).
