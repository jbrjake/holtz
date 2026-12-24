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
handoff: | # 2026-12-08T19:44Z claude (cbb6949f-9687-4ad5-94f3-0588019d7e28)
  Not started. Three owner rulings, 2026-12-08, in this task's comments:
  recon
  records the lint command, recon records the interpreter too, and a
  target
  with no linter records `none` and the gate passes.
  
  Proposed build, to confirm against the rulings before code (ask if a
  detail below is not settled by them):
  
  - events.toml: one recon-only event (`available_in_states = ["recon"]`,
  as
  line 497's event does) carrying the lint command (or `none`) and the
  interpreter. Producer `agent:cli`; declare it so enforcement_lint H1
  sees a
  write path.
  - A gate before the fix loop requires it (recon_complete or
  fix_loop_start;
  pick by what the transitions say).
  - transitions.toml:541 and :580: replace `${HOLTZ_LINT:-ruff check .}`
  with a
  script under enforcement/scripts/ that reads the recorded command from
  the
  ledger (verify_suite.py's own ledger reads are the pattern) and runs it,
  passing on `none` and failing closed, naming the event, when none is
  recorded. $HOLTZ_LINT is then read nowhere.
  - verify_suite.py: the recorded interpreter replaces `$HOLTZ_PYTHON` in
  the
  selection (in-tree venv, then recorded, then python3). The script is a
  trusted caller: rerun scripts/hash-trusted-callers.sh.
  - Skill text: phase-recon.md Step 1 records the event (Step 1 already
  finds
  the linter and writes it to step1-toolchain.md ## Lint);
  phase-fix-loop.md
  :266-271 loses the export instruction. No rationale in skill files.
  - SUMMARY/STATUS say "lint not checked" when `none` was recorded
  (renders).
  - Tests that set HOLTZ_LINT=true or HOLTZ_PYTHON
  (test_gate_escapes.py:73,
  test_e2e_audit_flow.py:1014 and :1105,
  test_enforcement_config.py:444-475,
  test_enforcement_lint.py:1774-1781) move to recording the event.
  Contract
  tests and contract_gate for the new skill command; a hook_e2e for the
  recon-only refusal; enforcement_contract --write for the generated doc.
  
  Facts this rests on (all 2026-12-08): an `export` does not reach the
  next
  Bash call in Claude Code 2.1.339 (headless probe printed `probe=[]`);
  `_bash_references_blocked_sahjhan` passes `HOLTZ_LINT=true sahjhan …
  transition …`; pristine tqdm 35a6ee9 fails `ruff check .` (19 errors)
  and
  passes `python3 -m flake8 --max-line-length 99 tqdm tests`.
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
