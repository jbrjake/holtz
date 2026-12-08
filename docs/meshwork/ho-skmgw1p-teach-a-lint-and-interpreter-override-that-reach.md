---
id: ho-skmgw1p
title: Teach a lint and interpreter override that reaches the gates
category: fixes
parent: ho-c3wabwr
seq: 65
verify: lacks skills/holtz/references/phase-fix-loop.md /once at run start/
docs:
  - skills/holtz/references/phase-fix-loop.md#step-14-lens-rotation
relates: [ho-nkq5p22]
status: open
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
