---
id: ho-j9e2ngx
title: Say when post_tool_hook drops a tool event's ledger write on a timeout
status: done
category: fixes
discovered-from: ho-kzytx3y
verify: lacks enforcement/hooks/post_tool_hook.py /contextlib\.suppress\(OSError/
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f8-every-read-and-write-is-recorded-twice
seq: 129
created: 2026-11-18T00:29Z
---

Found while doing ho-kzytx3y. `post_tool_hook._record_event` writes each
tool event (`bash_command`, `file_read`, `source_edit`, `file_search`) with
`subprocess.run(..., timeout=5)` inside `contextlib.suppress(OSError,
subprocess.TimeoutExpired)`, so a write that times out is dropped and nothing
says so. ho-hgdy3td instrumented every `except (OSError, TimeoutExpired)` that
calls sahjhan; this one is spelled `contextlib.suppress` and was not counted.

Observed on 2026-11-17, in two of seven runs of
`tests/test_concurrent_ledger_writers.py` inside larger batches, both while
the machine's load average was about 14 and the batch ran 2-4x its usual time:
"19 of 20 bash_command events landed" and "995 of 996 bash_command events
landed". The other five runs, and the unmodified tree's control, passed.

Shape: name the dropped write on stderr as ho-hgdy3td's sites do, and decide
whether a dropped tool event is a warning during a fresh audit (the stall and
edit-count monitors read these). A test with a stand-in sahjhan whose `event`
hangs past the timeout. Instrumentation first; no timeout change in the same
commit.

## log
- 2026-11-18T00:29Z created
- 2026-11-18T00:40Z open→doing — claimed by claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)
- 2026-11-18T00:46Z doing→done — verify exit 0 @ 3d1dabe+1
