---
id: ho-183m4q8
title: Render the audited project and run number in STATUS.md
category: fixes
seq: 18
parent: "ho-z4x8jgy"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f9-status-names-the-protocol-as-the-project
verify: "all(lacks enforcement/templates/status.md.tera /\\*\\*Project:\\*\\* \\{\\{ protocol\\.name \\}\\}/, lacks enforcement/templates/summary.md.tera /\\*\\*Project:\\*\\* \\{\\{ protocol\\.name \\}\\}/, contains tests/test_render_names_the_project.py /def test_/)"
status: done
created: 2026-10-22T18:05Z
needs: [ho-whmfx2g, ho-k22fh14]
blocked-reason:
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
- 2026-12-08T00:04Z blocked→open
- 2026-12-08T00:04Z open→doing — claimed by claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)
- 2026-12-08T00:10Z doing→done — verify exit 0 @ 4cec72e+4

## comments
- 2026-12-08T00:04Z [claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)] Unblocked: the Run line is fixed by the sahjhan 0.29.0 pin (709a242, ho-k22fh14); the five run-scoped renders print the run reached through the marker. What is left is holtz's own Project line. Verify widened before the work, not to pass it: summary.md.tera:7 carries the same `**Project:** {{ protocol.name }} v{{ protocol.version }}` line, which names the protocol where the audited project belongs, so both templates are in scope, plus a test file. The project comes from the same rule merge_punchlists._CONTEXT_SQL uses for the run's project: the latest event carrying both project and run.
