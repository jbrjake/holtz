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
status: open
created: 2026-12-08T19:18Z
handoff: | # 2026-12-26T02:03Z claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
  Not started in code. The three owner rulings of 2026-12-08 are in the
  comments and
  settle the design: recon records the lint command and the interpreter,
  and a target
  with no linter records `none` and passes. Worked out 2026-12-26, against
  the code:
  
  **Event.** `toolchain_recorded` in events.toml, with `lint` (a command,
  or `none`)
  and `python` (a path, or `python3`), beside `test_excluded`, which is
  the pattern to
  follow: `available_in_states = ["recon"]` is read by lint only, so the
  reader has to
  apply the window itself, as `excluded_tests` in verify_suite.py does
  with its
  `seq < first state_transition out of recon`. Take the latest row in the
  window.
  
  **Gate: `recon_complete`, not `fix_loop_start`.** The window shuts when
  recon ends,
  so a gate any later would refuse something the run can no longer record.
  
  **Readers.** A new `enforcement/scripts/run_lint.py` for the two lint
  gates
  (`${HOLTZ_LINT:-ruff check .}` in transitions.toml, `set complete
  perspective` and
  `converge`): pass on `none`, run the command otherwise, fail naming the
  event when
  nothing is recorded. Give both gates `evidence = "toolchain_recorded"`
  (H10), and an
  intent that names the script (H12). `suite_python` in verify_suite.py:
  in-tree venv,
  then recorded, then `python3`. Put the query in one module both import.
  
  **Text.** phase-recon.md Step 1 teaches the event next to
  `test_excluded`;
  phase-fix-loop.md "Test / lint for non-standard targets" loses the
  exports; the
  comment above `fix_commit` in transitions.toml, `_recorded_command.py`
  (the
  INTERPRETERS comment and the last line of the refusal) and two messages
  in
  verify_suite.py name `$HOLTZ_PYTHON`. STATUS.md and SUMMARY.md say lint
  was not
  checked when `none` was recorded; showing the command otherwise costs
  one line.
  
  **Tests that lean on the variables.** `HOLTZ_LINT=true`:
  test_gate_escapes.py:73,
  test_e2e_audit_flow.py:1117, test_lens_scoped_completion.py:637 (a list
  of gate
  names). `HOLTZ_PYTHON`: `_REAL_PYTHON` in test_verify_suite.py, used 10
  times in
  repos that have no ledger, which is the most work;
  test_e2e_audit_flow.py:1012;
  TestTheSuiteInterpreter. test_enforcement_config.py:443 pins the
  override itself and
  goes. test_recorded_command_shapes.py only uses the name as a sample
  assignment.
  Any test that leaves recon through the real gate needs the new event.
  
  verify_suite.py is a trusted caller: rerun
  scripts/hash-trusted-callers.sh.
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
