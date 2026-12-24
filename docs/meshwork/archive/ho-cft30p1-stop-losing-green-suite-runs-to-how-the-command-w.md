---
id: ho-cft30p1
title: Stop losing green suite runs to how the command was typed
category: fixes
parent: ho-tk3yh0c
seq: 42
verify: contains tests/test_recorded_command_shapes.py /def test_[a-z0-9_]*names_the_pipe/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f10-green-suite-runs-are-lost-to-the-recorders-spelling
status: done
created: 2026-12-23T18:06Z
---
53 of 305 green `--record` runs were not recorded, 51 of them piped or
redirected.

- A green run prints 7 to 10 KB, which is why agents pipe it. Print a summary on
  green and the output on red.
- The refusal does not name the pipe, and its suggested line drops `--scope` and
  the environment prefix.
- `PASS: suite green` prints whether or not anything was recorded, and success is
  never confirmed.
- A run the harness moves to the background is reported as truncated output.

Refusing the shape before the run, not after, would save the suite time.

Done when the message names the fault, keeps the caller's scope, and a recorded
green says it was recorded.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T20:14Z open→doing — claimed by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-24T20:14Z doing→done — verify exit 0 @ b165793+12

## comments
- 2026-12-24T20:14Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] Not built: refusing the line before the suite runs, which the body floats to save suite time. It would be a new block on every Bash call, and short green output plus a warning that names the pipe should leave little to save. Measure it on the next run. Replayed over run 2's 52 lost lines: every fault named, every offered line taken by the recorder, no scope changed.
