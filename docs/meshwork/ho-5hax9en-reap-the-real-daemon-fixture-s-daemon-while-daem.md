---
id: ho-5hax9en
title: "Reap the real_daemon fixture's daemon while daemon stop waits, not after its 5 s poll"
status: open
category: fixes
verify: contains tests/conftest.py /stopper = subprocess\.Popen/
docs:
  - CLAUDE.md#running-tests
seq: 37
created: 2026-10-28T17:42Z
---

Every `real_daemon` test's teardown takes about 5 s, and 206 tests use the
fixture (`pytest --collect-only --fixtures-per-test`): roughly 17 of the full
suite's ~25 minutes.

**Cause, measured 2026-10-28.** `tests/conftest.py`'s `real_daemon` starts the
daemon with `subprocess.Popen`, so the daemon is pytest's child. Teardown runs
`sahjhan daemon stop` with `timeout=5`. sahjhan's `cmd_daemon_stop`
(`src/cli/daemon_cmd.rs:59`) sends SIGTERM, then polls `kill(pid, 0)` every
100 ms for up to 5 s. The daemon exits at once, but it stays a zombie until its
parent, pytest, reaps it, and `kill(pid, 0)` succeeds on a zombie. So stop
always waits out its full 5 s. The fixture's `timeout=5` then expires and is
suppressed, and the SIGTERM fallback reaps it.

Probe, identical on 0.28.2 and 0.28.3: `daemon stop` against a `Popen`-started
daemon returned in 5.20 s. With the daemon reaped (`proc.wait()`) while stop
runs, the daemon was gone at 0.08 s and stop returned at 0.11 s, exit 0.

**Shape.** In teardown, start `daemon stop` with `Popen` (as `stopper`), reap
`daemon_proc` with `wait(timeout=5)` while it runs, then wait for `stopper`.
Keep the SIGTERM/SIGKILL fallback for a daemon that does not exit. Measure a
real-daemon test's teardown before and after with `--durations`.

Not a sahjhan ask: in a real session the daemon is not a zombie child of the
process that runs `daemon stop`.

## log
- 2026-10-28T17:42Z created
