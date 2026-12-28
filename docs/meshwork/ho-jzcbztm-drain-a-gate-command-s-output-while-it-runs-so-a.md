---
id: ho-jzcbztm
title: "Drain a gate command's output while it runs, so a long report does not time out"
status: open
category: asks
to: sahjhan
verify: contains tests/test_sahjhan_integration.py /def test_[a-z0-9_]*gate_output_fills_the_pipe/
docs:
  - docs/ARCHITECTURE.md#enforcement-hooks
seq: 902
created: 2026-12-28T19:04Z
---

From holtz (sahjhan 0.29.2). A gate command that prints more than the pipe holds is
reported as timed out, even when it exits 0. Reproduced on macOS with a
`command_succeeds` gate, `timeout = 5`, whose command prints N bytes and exits 0:

| bytes | result |
|---|---|
| 1,000 | pass, 0.1 s |
| 60,000 | pass, 0.1 s |
| 70,000 | "timed out after 5s", 5.1 s |
| 500,000 | "timed out after 5s", 5.0 s |

`run_shell_output_with_timeout` (`src/gates/command.rs`) polls `try_wait` and reads
stdout and stderr only once the child has exited. A child that fills either pipe
blocks on its write and never exits.

The same function's timeout does `child.kill()`, which reaches the `sh` and not what
it started. A linter or test run that outlasts its gate goes on running, by reading;
not measured.

**What would resolve it.** Both streams are drained while the command runs, so its
output has no bearing on its result. On a timeout, everything the command started is
stopped.

**Effect on holtz.** None now. The one gate command that could print that much,
`run_lint.py`, prints only a tail, and stops what it started itself.

**Not blocking.** No holtz task or release waits on it.

On adoption, holtz adds the test its `verify:` names: a gate command that prints
200,000 bytes and exits 0 passes.

## log
- 2026-12-28T19:04Z created
