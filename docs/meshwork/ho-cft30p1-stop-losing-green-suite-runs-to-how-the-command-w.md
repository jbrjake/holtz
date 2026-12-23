---
id: ho-cft30p1
title: Stop losing green suite runs to how the command was typed
category: fixes
parent: ho-tk3yh0c
seq: 42
verify: contains tests/test_recorded_command_shapes.py /def test_[a-z0-9_]*names_the_pipe/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f10-green-suite-runs-are-lost-to-the-recorders-spelling
status: open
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
