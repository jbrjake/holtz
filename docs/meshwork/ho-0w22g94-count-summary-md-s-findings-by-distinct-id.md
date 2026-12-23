---
id: ho-0w22g94
title: Count SUMMARY.md's findings by distinct id
category: fixes
seq: 84
parent: ho-mprnsxf
docs:
  - skills/holtz/references/phase-finalize.md#step-20-finalize
verify: "all(exists tests/test_summary_render.py, contains tests/test_summary_render.py /def test_[a-z0-9_]*distinct_id/)"
status: open
created: 2026-12-23T15:55Z
---
`enforcement/templates/summary.md.tera` applies `unique_by(attribute="fields.id")`
to `resolutions` and `deferrals` but not to `findings`, though its comment says
it does. A finding re-filed under its existing id is a correction, and here it
counts twice. `status.md.tera`, `punchlist.md.tera`, `punchlist-archive.md.tera`
and `deferred.md.tera` all filter `findings`.

tqdm run 2's ledger has 476 `finding` events with 461 distinct ids, 302
`finding_resolved` and 14 `finding_deferred`. The summary would say 476 found
and 160 open; the run had 461 and 145.

The same `findings` feeds the per-severity table, the per-lens table and the
Justine list, so each of them double-counts too.

Done when `tests/test_summary_render.py` holds a test whose name carries
`distinct_id` that re-files a finding under its id and checks the totals, the
open count and the severity table.

## log
- 2026-12-23T15:55Z created
