---
id: ho-2g0agqs
title: Write SUMMARY.md when the run converges
category: fixes
seq: 10
parent: ho-mprnsxf
docs:
  - skills/holtz/references/phase-finalize.md#step-20-finalize
verify: "all(exists tests/test_summary_render.py, contains tests/test_summary_render.py /def test_[a-z0-9_]*written_at_convergence/)"
status: done
created: 2026-12-23T15:55Z
---
`enforcement/renders.toml` gives `SUMMARY.md` `trigger = "on_state"` and
`state = "converged"`. sahjhan has no such trigger: `render_triggered`
(`src/render/engine.rs`, v0.29.0) is only ever called with `on_transition` or
`on_event`, and `RenderConfig` has no `state` field. The entry is skipped
without a message. The finished tqdm run has no `SUMMARY.md`.

What reads it: `phase-finalize.md` Step 20 says `finalize` renders it;
`SKILL.md`'s resume logic (diagram and step 5) takes its existence as "a prior
run completed", so a finished run is not recognised; and
`recommendation-escalation.md` reads it from the archive.

Why no test saw it: `tests/test_render_names_the_project.py:85` says SUMMARY.md
"renders on ``converged``" but writes it with a bare `sahjhan render`, which
ignores triggers. Correct that docstring with the fix.
`tests/test_enforcement_lint.py` also uses `on_state` in two fixtures.

Open, and the owner's call. The file must not appear before convergence,
because its existence is the marker; that rules out `on_transition`. Routes:

- `on_event`, keyed to an event recorded only once the run has converged, for
  example one that `confirm_convergence` emits. The engine already fires
  `on_event` renders for the events a transition emits
  (`src/cli/transition.rs`, `render_after_transitions`). No engine change and
  no step for the agent to remember.
- `on_state` in sahjhan, which is an ask.
- Step 20 runs `sahjhan render` before `finalize`. The issue's author ran it
  on a copy of the finished run and it wrote the file. It is one more command
  for the agent to skip.

Done when `tests/test_summary_render.py` holds a test whose name carries
`written_at_convergence` that takes a run to `converged` with the real binary
and shipped config, and finds the file there and absent before.

## log
- 2026-12-23T15:55Z created
- 2026-12-24T01:31Z open→doing — claimed by claude (f2ede077-1ebe-481a-b054-b895568764e4)
- 2026-12-24T01:33Z doing→open
- 2026-12-24T01:45Z open→doing — claimed by claude (f2ede077-1ebe-481a-b054-b895568764e4)
- 2026-12-24T01:49Z doing→done — verify exit 0 @ 1789e08+13

## comments
- 2026-12-24T01:31Z [claude (f2ede077-1ebe-481a-b054-b895568764e4)] Owner, 2026-12-23, in session, chose from three options (at convergence / at finalize / the agent runs a render): "At convergence (Recommended)". The option read: confirm_convergence emits an event and the render fires on it, so the agent has no step to forget; a run that converges but is never finalized still gets its summary; Steps 17-20 come after it, so the resume diagram in SKILL.md is also fixed to check for an active run before it checks for SUMMARY.md.
