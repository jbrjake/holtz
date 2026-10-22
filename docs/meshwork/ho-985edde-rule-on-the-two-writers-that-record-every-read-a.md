---
id: ho-985edde
title: Rule on the two writers that record every Read and Write
category: rulings
labels: [owner-call]
seq: 165
parent: "ho-z4x8jgy"
relates: [ho-8pgmnbn]
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f8-every-read-and-write-is-recorded-twice
status: open
created: 2026-10-22T18:05Z
verify: contains docs/meshwork/ho-985edde-rule-on-the-two-writers-that-record-every-read-a.md /^- 2026-\d\d-\d\d owner ruled/
---
A candidate item, unruled. Every Read lands two `file_read` events. One comes
from sahjhan's `hooks.toml` auto_record, stamped `agent:hook-eval` and carrying
`file_path` only. The other comes from the CLI, stamped `agent:cli`, with
`line_start` and `tool` as well. `source_edit` gets the same pair. Run-1 had
168 `file_read` and 348 `source_edit` events, half from each writer. Is the
pair intended, and if not, which writer owns the fact? The mismatch between
the stamp (`agent:hook-eval`) and the declared producer
(`engine:auto_record:Read`) is ho-8pgmnbn's question.

Closes on a dated line the owner appends to this file.

## log
- 2026-10-22T18:05Z created
