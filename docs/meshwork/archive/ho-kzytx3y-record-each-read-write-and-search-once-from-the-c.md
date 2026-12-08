---
id: ho-kzytx3y
title: "Record each Read, Write and search once, from the courier"
category: fixes
seq: 128
discovered-from: ho-985edde
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f8-every-read-and-write-is-recorded-twice
verify: lacks enforcement/hooks.toml /\[hooks\.auto_record\]/
status: done
created: 2026-11-17T23:28Z
---
From ho-985edde's decision (2026-11-17). `sahjhan hook eval` appends each
`[hooks.auto_record]` event (stamped agent:hook-eval, `file_path` only), and
`post_tool_hook.py` records the same event again enriched (`tool`,
`line_start`, `edit_type`), so run-1 held every file_read and source_edit
twice. The only readers are the two warn hooks that count `source_edit`, which
therefore fire at half their thresholds. sahjhan's templates fill only
`{tool.file_path}`, and `tool` is a required field, so the courier is the one
writer: the three auto_record stanzas go and the courier decides the event
from the tool. Update `events.toml`'s producers and the generated contract in
the same commit; the thresholds stay as written.

## log
- 2026-11-17T23:28Z created
- 2026-11-18T00:05Z open→doing — claimed by claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)
- 2026-11-18T00:33Z doing→done — verify exit 0 @ a667efc+2
