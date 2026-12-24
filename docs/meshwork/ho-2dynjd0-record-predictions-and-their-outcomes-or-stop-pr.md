---
id: ho-2dynjd0
title: "Record predictions and their outcomes, or stop promising them in SUMMARY.md"
status: open
category: fixes
parent: ho-mprnsxf
discovered-from: ho-2g0agqs
verify: contains tests/test_enforcement_lint.py /def test_[a-z0-9_]*prediction_events_have_a_writer/
docs:
  - skills/holtz/references/phase-finalize.md#step-20-finalize
seq: 85
created: 2026-12-24T01:49Z
---

Two events the summary reads are recorded by nothing. No skill file, hook or
script teaches or writes `prediction` or `prediction_outcome`, so the
"Predictions" section of SUMMARY.md is an empty table on every run.
`scripts/enforcement_lint.py` says so as two H1 warnings, and warnings do not
fail the gate.

`phase-finalize.md` Step 20 also promises a "Prediction Accuracy" table by
confidence level. `summary.md.tera` has no such table: it lists one row per
prediction. Step 19 item 4 asks for prediction accuracy in the living punchlist,
and `finding`'s `predicted_by` holds a prediction index, so the predictions
themselves are made. They live in the recon file only.

Two ways to settle it: teach both events (recon records each prediction, the
merge or the fix loop its outcome) and render the table Step 20 describes; or
drop the section, the two event types and the Step 20 table. Which one is the
owner's call: the first adds commands to every run.

Done when the linter prints no H1 warning for either event, and Step 20 and the
template describe the same thing.

## log
- 2026-12-24T01:49Z created
