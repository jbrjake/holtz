---
id: ho-183m4q8
title: Render the audited project and run number in STATUS.md
category: fixes
seq: 18
parent: "ho-z4x8jgy"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f9-status-names-the-protocol-as-the-project
verify: lacks enforcement/templates/status.md.tera /\*\*Project:\*\* \{\{ protocol\.name \}\}/
status: blocked
created: 2026-10-22T18:05Z
claimed-by: claude (cd1d3326-43d1-4d8b-a276-33c92bd6d6ba)
needs: [ho-whmfx2g, ho-k22fh14]
blocked-reason: "Waits on ask ho-whmfx2g: the Run line's template_instance_id is missing from the render context for a ledger resolved through the active-ledger marker (reproduced on 0.28.3; with --ledger run-1 it renders 1). The Project line (protocol.name, not the audited project) is holtz's template and not yet changed."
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
- 2026-10-28T18:08Z open→doing — claimed by claude (cd1d3326-43d1-4d8b-a276-33c92bd6d6ba)
- 2026-10-28T18:11Z doing→blocked — Waits on ask ho-whmfx2g: the Run line's template_instance_id is missing from the render context for a ledger resolved through the active-ledger marker (reproduced on 0.28.3; with --ledger run-1 it renders 1). The Project line (protocol.name, not the audited project) is holtz's template and not yet changed.
