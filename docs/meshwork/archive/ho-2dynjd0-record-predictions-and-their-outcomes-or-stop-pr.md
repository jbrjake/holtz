---
id: ho-2dynjd0
title: Drop prediction scoring and keep the Step 4 list
status: done
category: fixes
parent: ho-mprnsxf
discovered-from: ho-2g0agqs
verify: "all(contains tests/test_enforcement_lint.py /def test_[a-z0-9_]*something_reads_has_a_writer/, contains tests/test_taught_command_fields.py /def test_[a-z0-9_]*field_the_schema_lacks/, lacks enforcement/events.toml /predict/, lacks enforcement/templates/summary.md.tera /[Pp]redict/)"
docs:
  - skills/holtz/references/phase-finalize.md#step-20-finalize
seq: 85
created: 2026-12-24T01:49Z
---

Owner ruling, 2026-12-23 (comment): drop predictions unless there is a good
reason for them. The tqdm run splits them in two.

**Kept: the list Step 4 writes.** 14 of the 15 HIGH findings of the first audit
pass, and 72 of its 133 findings, name one of its 64 predictions. Steps 6-8 take
their order from it, and Justine tests her own before anything else. There is no
run without a list to compare with, so this shows the list led to the findings,
not that they would have been missed. Its Outcome line stays: it is how an entry
nobody looked at shows.

**Dropped: the scoring.** The run scored 98% and its own notes call the figure
inflated, because the predictions were written after reading the code. Nothing
acts on it. That covers the `prediction` and `prediction_outcome` events, which
nothing records; the Predictions section of SUMMARY.md, empty on every run; the
Prediction Accuracy tables promised in Step 20, the living punchlist and
Justine's summary; the scorecard and the "Predicted by" callout; and
`predicted_by`, required on every finding and empty on 389 of the run's 461.

`validate_punchlist.py` still reads a `**Predicted:**` line, for punchlists
already written.

Done when the linter has no H1 warning and a test fails if one comes back, and
no taught command names a field `events.toml` does not declare.

## log
- 2026-12-24T01:49Z created
- 2026-12-24T03:09Z open→doing — claimed by claude (f2ede077-1ebe-481a-b054-b895568764e4)
- 2026-12-24T03:13Z doing→done — verify exit 0 @ 1889e41+43

## comments
- 2026-12-24T03:09Z [claude (f2ede077-1ebe-481a-b054-b895568764e4)] Owner, 2026-12-23, in session. Asked whether holtz should record predictions or stop promising them in SUMMARY.md, verbatim: "Drop predictions unless there is a good reason for them."
