---
id: ho-ssps2bk
title: Stop holtz-start's receipt claiming the agent's shell is sandboxed
category: fixes
parent: "ho-9sszgx6"
seq: 80
verify: lacks enforcement/hooks/sandbox_control.py /shell is sandboxed and cannot reach/
docs:
  - skills/holtz/references/phase-recon.md#confirm-the-boundary-before-anything-else
relates: ["ho-0188cpz"]
status: done
created: 2026-12-08T04:19Z
---
`sandbox_control.arm()` returns "HOLTZ ARMED. The agent's shell is sandboxed
and cannot reach the daemon socket" (`enforcement/hooks/sandbox_control.py:540`)
after writing the settings and passing `_check_boundary`. That check's verdict
is sahjhan's fuse reading the settings on disk; `protocol.toml`'s `[daemon]`
comment says so ("the fuse reads configuration, not kernel state"). Neither
observes the running session, and a hook cannot probe the agent's shell.

tqdm run 2: the receipt printed at 03:39:15 and the daemon logged
`boundary verified`; 18 s later the agent's shell connected to the socket
(`BOUNDARY: exposed`). Only `boundary_check.py`'s `connect()` saw it.

The claim also appears in an `enforcement/events.toml:715` comment and the
`tests/test_suite_courier.py:3` docstring, as design intent. Judge each.

## log
- 2026-12-08T04:19Z created
- 2026-12-26T01:22Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-26T01:22Z doing→done — verify exit 0 @ b6dd205+14
