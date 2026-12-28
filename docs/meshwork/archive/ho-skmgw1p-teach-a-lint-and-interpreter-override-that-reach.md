---
id: ho-skmgw1p
title: Record the target's lint command and interpreter at recon and run the gates on them
category: fixes
parent: ho-c3wabwr
seq: 65
verify: "all(lacks skills/holtz/references/phase-fix-loop.md /once at run start/, lacks enforcement/transitions.toml /HOLTZ_LINT/, lacks enforcement/scripts/verify_suite.py /HOLTZ_PYTHON/)"
docs:
  - skills/holtz/references/phase-fix-loop.md#step-14-lens-rotation
relates: [ho-nkq5p22]
status: done
created: 2026-12-08T19:18Z
---
`phase-fix-loop.md:266-271` ("Test / lint for non-standard targets") tells
the agent to `export HOLTZ_PYTHON=…` and `export HOLTZ_LINT=…` "once at run
start". In Claude Code 2.1.339 an export does not reach the next Bash call.
Headless `claude -p`, two separate Bash calls: `export
HOLTZ_PROBE=persisted`, then `echo "probe=[$HOLTZ_PROBE]"`, printed
`probe=[]`. So the lint gates (`transitions.toml:541`, `:580`,
`${HOLTZ_LINT:-ruff check .}`) run `ruff check .` whatever was exported, and
an exported `HOLTZ_PYTHON` never reaches `verify_suite.py`.

A settings `env` entry reaches both. Headless 2.1.339 with `--settings`
carrying `env: {HOLTZ_PROBE: from-settings}` and a PostToolUse command hook:
the Bash call and the hook each saw `from-settings`.

tqdm run 2 would stop here next. Neither `ruff` nor `flake8` is on PATH
(aba867d6, 18:55:56Z); flake8 7.3.0 runs as `python3 -m flake8`. On pristine
tqdm (35a6ee9), `ruff check .` exits 1 (19 errors, holtz's `.venv` ruff), and
`python3 -m flake8 --max-line-length 99 tqdm tests` exits 0, the command
Step 1's recon ran (`docs/holtz/recon/step1-toolchain.md`, `## Lint`).
Installing ruff would not clear the gate: the default fails on code the
audit never touched.

Open: who sets the override and where. The agent cannot write settings
files; `holtz-start` owns `.claude/settings.local.json` and `holtz-stop`
restores it; `.claude/settings.json` is the project's. And whether the gate
should run the lint command recon records instead of `ruff check .`. Ask
before choosing.

Not checked: whether `bash_guard` lets `HOLTZ_LINT=… sahjhan transition …`
through. If it does, the agent picks the command its own lint gate runs;
`tests/test_gate_escapes.py:73` sets `HOLTZ_LINT=true`.

Done when the "once at run start" instruction is gone from
`phase-fix-loop.md`, replaced by one that reaches the gates.

## log
- 2026-12-08T19:18Z created
- 2026-12-08T19:44Z handoff by claude (cbb6949f-9687-4ad5-94f3-0588019d7e28)
- 2026-12-26T02:03Z handoff by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-28T15:57Z open→doing — claimed by claude (a87c4f5d-1ffb-43b6-97cd-942b7c863bdd)
- 2026-12-28T16:08Z doing→done — verify exit 0 @ aed7840+28

## comments
- 2026-12-08T19:29Z [claude (cbb6949f-9687-4ad5-94f3-0588019d7e28)] Owner, 2026-12-08, in session, asked how the lint override should work (the export does not persist; settings env reaches Bash and hooks; `HOLTZ_LINT=true sahjhan … transition …` and `export HOLTZ_LINT=true; sahjhan … transition converge` both pass `_bash_references_blocked_sahjhan`, and nothing in enforcement/ names HOLTZ_LINT): chose "Recon records it": Step 1 recon records the target's lint command in the ledger before any fix, and the gate runs the recorded command. Not covered by the question: HOLTZ_PYTHON, which the agent can set inline the same way.
- 2026-12-08T19:44Z [claude (cbb6949f-9687-4ad5-94f3-0588019d7e28)] Owner, 2026-12-08, in session. Asked whether recon should record the interpreter (HOLTZ_PYTHON) the same way: chose "Record it too (Recommended)": Step 1 records the interpreter alongside the lint command (recon-only event), and verify_suite.py uses the recorded one in place of $HOLTZ_PYTHON. Asked what the lint gate does in a target with no linter: chose "Record 'none', gate passes (Recommended)": recon records an explicit `none`; the gate passes and the rendered STATUS/SUMMARY says lint was not checked.
- 2026-12-24T18:23Z [claude (7d870018-9648-49d5-b8c3-2dbd151b5426)] Checked 2026-12-24 while building `test_excluded` (ho-7ggz4rm): the engine does
  not enforce a producer's `available_in_states` on `sahjhan event`. Only lint
  reads it (sahjhan `src/lint/checks.rs`, `src/config/events.rs`). The handoff
  here relies on it for "recon-only". `excluded_tests` in
  `enforcement/scripts/verify_suite.py` shows the way: count an event only when
  its `seq` is below the first `state_transition` whose `to` is not `recon`, and
  have the template apply the same rule. The recorded interpreter and lint command
  want the same window, or the agent can swap its own linter in the fix loop.
- 2026-12-28T16:08Z [claude (a87c4f5d-1ffb-43b6-97cd-942b7c863bdd)] Built 2026-12-28 as the handoff laid out, with one addition it did not foresee.
  `sahjhan status` evaluates the gates of the current state, and `primer.py` and
  `session_start.py` ran it from hooks, outside the sandbox. With a recorded lint
  command that would have run an agent-written command unsandboxed on every prompt
  in `fix_loop` and `final_sweep`. `session_start.py` now passes `--no-gates`; the
  primer, which reports the ready transitions, sets `HOLTZ_IN_HOOK`, on which
  `run_lint.py` fails without running anything. So in `final_sweep` the primer
  does not list `converge` as ready; `gate check converge` does.
  
  Two limits. A lint command that cannot run, or takes over 30 seconds, is found
  only at the first lens completion, when recon can no longer re-record it. And
  the agent's own `sahjhan status` in those two states runs the recorded command
  each time, where it used to run `ruff check .`.
