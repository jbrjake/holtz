---
id: ho-wa390rv
title: Write the sandbox settings file atomically
category: fixes
parent: ho-zbavnmz
seq: 54
verify: contains tests/test_sandbox_control.py /def test_[a-z0-9_]*atomic/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f17-a-settings-write-can-look-like-a-missing-boundary
status: done
created: 2026-12-23T18:06Z
---
`_write_json` (`sandbox_control.py:221`) opens `settings.local.json` with `"w"`,
which empties it first. The daemon reads that file on every request, so a request
in between is refused with "AUDIT BOUNDARY MISSING … Only a human can fix it". It
happened once in tqdm run 2, while `spill_guard.py` was adding a deny rule. The
cause is inferred from timing; reproduce it first.

Write a temporary file beside it and `os.replace` it.

Done when the named test shows a reader never sees an empty or partial file.

## log
- 2026-12-23T18:06Z created
- 2026-12-26T01:22Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-26T01:22Z doing→done — verify exit 0 @ b6dd205+10
