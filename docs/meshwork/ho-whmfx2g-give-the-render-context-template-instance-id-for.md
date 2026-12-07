---
id: ho-whmfx2g
title: Give the render context template_instance_id for a ledger resolved through the active-ledger marker
status: open
category: asks
parent: ho-z4x8jgy
to: sahjhan
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f9-status-names-the-protocol-as-the-project
seq: -10
created: 2026-10-28T18:11Z
verify: contains docs/meshwork/ho-whmfx2g-give-the-render-context-template-instance-id-for.md /^- 2026-\d\d-\d\d answered by sahjhan v\d+\.\d+\.\d+/
---

From holtz (sahjhan 0.28.3, `7ae907b`). A render reads `template_instance_id`
only when the event named its ledger with `--ledger`. A ledger reached through
the active-ledger marker renders without it. Holtz never passes `--ledger`:
the skill runs `ledger create --from run 1 --activate` and every later command
resolves run-1 through the marker. So holtz's STATUS.md prints `Run: ?` all
run long (tqdm run-1 postmortem §F9, holtz#ho-183m4q8).

Reproduced on 0.28.3, with holtz's config, after
`ledger create --from run 1 --activate` and `transition run_start`:

| how the `finding` reaches run-1 | STATUS.md |
|---|---|
| active-ledger marker, no flag | `**Run:** ?` |
| `--ledger run-1` | `**Run:** 1` |
| `sahjhan render`, no flag | `**Run:** ?` |

`ledgers.toml` holds `instance_id = "1"` and `template = "run"` for run-1.

**Where.** `build_context` (`src/render/engine.rs:576-589`) injects
`template_instance_id` and `template_name` only when the engine has an
`active_ledger_name`. Every caller sets that from `targeting.ledger_name`,
and `targeting.ledger_name` is `cli.ledger`, the flag alone
(`src/main.rs:509`). The marker is read only when the ledger is opened
(`resolve_ledger_from_targeting`, `src/cli/commands.rs:296`), and the name it
resolves never reaches the render engine. Callers that build the engine this
way: `src/cli/transition.rs:64-66` (event renders), `:490-492` (transition
renders), `src/cli/status.rs:378-380`, `src/cli/render.rs:65-67` and
`:122-124`. The daemon builds its own targeting at `src/daemon/mod.rs:867` and
`:941`.

**What would resolve it.** The render engine gets the name of the ledger the
command actually wrote to, or rendered from, whether a flag or the marker
picked it. The test: `ledger create --from run 1 --activate`, then an `event`
with an `on_event` render and no `--ledger`, renders a template's
`{{ template_instance_id }}` as `1`. The same holds for an `on_transition`
render and for `sahjhan render`.

## log
- 2026-10-28T18:11Z created
