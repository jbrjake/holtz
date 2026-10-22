---
id: ho-183m4q8
title: Render the audited project and run number in STATUS.md
category: fixes
seq: 18
parent: "ho-z4x8jgy"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f9-status-names-the-protocol-as-the-project
verify: lacks enforcement/templates/status.md.tera /\*\*Project:\*\* \{\{ protocol\.name \}\}/
status: open
created: 2026-10-22T18:05Z
---
`enforcement/templates/status.md.tera:4` prints
`**Project:** {{ protocol.name }} v{{ protocol.version }}`, which is "holtz
v1.0.0" on a tqdm run. `:8` printed `Run: ?` (`template_instance_id`) while
`run-1` was active. Every `finding` carries `project=`, and the active-ledger
marker names the run.

Check first whether `template_instance_id` is missing from sahjhan's render
context for a ledger made by `ledger create --from run 1`. If the gap is the
engine's, it becomes an ask (`--to sahjhan`) and this task waits on it.

## log
- 2026-10-22T18:05Z created
