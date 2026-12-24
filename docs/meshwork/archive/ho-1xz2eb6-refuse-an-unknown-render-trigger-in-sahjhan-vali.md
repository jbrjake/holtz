---
id: ho-1xz2eb6
title: Refuse an unknown render trigger in sahjhan validate
category: asks
seq: 0
to: sahjhan
parent: ho-mprnsxf
docs:
  - skills/holtz/references/phase-finalize.md#step-20-finalize
verify: "all(exists tests/test_unknown_render_trigger.py, contains tests/test_unknown_render_trigger.py /def test_[a-z0-9_]*validate_refuses/)"
status: done
created: 2026-12-23T15:55Z
---
From holtz (sahjhan 0.29.0). A `[[renders]]` entry whose `trigger` is neither
`on_transition` nor `on_event` never renders, and nothing says so.
`render_triggered` (`src/render/engine.rs`) skips an entry whose trigger does
not equal the one it was called with. Validation step 9 (`src/config/mod.rs`,
"Render event type validation") looks only at `on_event` entries.
`RenderConfig` (`src/config/renders.rs`) does not deny unknown fields, so a
stray `state = "converged"` is dropped too.

holtz's `renders.toml` has carried `trigger = "on_state"` with `state =
"converged"` for `SUMMARY.md`. `sahjhan validate` prints `valid.`, and an audit
that converged and finalized on 2026-12-23 never got the file (GitHub
jbrjake/holtz#91).

**What would resolve it.** `sahjhan validate` reports an error that names the
target and the trigger when `trigger` is not one the engine fires. The test:
holtz's config as of f5d1d72 exits non-zero and names `SUMMARY.md` and
`on_state`; with that entry on a known trigger it validates. An error for an
unknown key in a `[[renders]]` entry would have caught the same mistake.

This does not ask for an `on_state` trigger. How holtz writes `SUMMARY.md` at
convergence is a separate task here, and the owner has not chosen a route.

**For holtz, when the answer arrives:** a sahjhan that refuses the trigger
refuses holtz's shipped config until `SUMMARY.md` is on a trigger the engine
has. That task lands before the pin moves.

## log
- 2026-12-23T15:55Z created
- 2026-12-24T01:59Z open→done — verify exit 0 @ 6aebbf5+5
