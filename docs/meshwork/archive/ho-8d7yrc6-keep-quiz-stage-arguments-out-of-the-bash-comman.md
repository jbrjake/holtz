---
id: ho-8d7yrc6
title: Keep quiz_stage arguments out of the bash_command ledger events
category: fixes
seq: 13
parent: "ho-z4x8jgy"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f2-quiz-answers-reach-the-ledger-and-the-transcripts
verify: "all(exists tests/test_quiz_stage_stays_off_the_ledger.py, contains tests/test_quiz_stage_stays_off_the_ledger.py /def test_/)"
status: done
created: 2026-10-22T18:05Z
---
`enforcement/hooks/post_tool_hook.py:92` records each Bash command verbatim as
a `bash_command` event. So every `quiz_stage.py --question … --answer …` the
generation subagent runs lands in `docs/holtz/runs/N/ledger.jsonl`, which any
agent can read with `cat`. On tqdm run-1 that came to 74 such events, 71 of
them carrying `--answer`. #73's design keeps the bank vault-only for exactly
this reason.

Record that a staging happened without its arguments, or skip it, and check
every other path that persists the command line: `quiz_capture.py`'s own
events and warnings, and every consumer of `bash_command`. Find the consumers
before changing the event's fields (`ENFORCEMENT-CONTRACT.md`,
`transitions.toml`, `protocol.toml`).

hook_e2e, by subprocess: a `quiz_stage.py` PostToolUse event leaves no
`--answer` text anywhere in the ledger. Run it RED on the unmodified hook
first.

The copies in the subagent's transcript are the ruling task's question, not
this one's.

## log
- 2026-10-22T18:05Z created
- 2026-10-22T18:10Z handoff by claude (d6a43484-34e3-4240-af95-e90af6bbf809)
- 2026-10-22T18:10Z handoff by claude (d6a43484-34e3-4240-af95-e90af6bbf809)
- 2026-10-27T22:53Z open→doing — claimed by claude (5d9e7fa6-7a3e-4163-a747-c8adfa47b414)
- 2026-10-27T23:04Z doing→done — verify exit 0 @ f3564c6+1

## comments
- 2026-10-27T23:04Z [claude (5d9e7fa6-7a3e-4163-a747-c8adfa47b414)] Fixed in f3564c6 (v0.170.17). A Bash command line that names quiz_stage.py is recorded as `bash_command` with command=`quiz_stage.py (arguments withheld; the quiz bank stays in the vault)`. The row is still written, because `audit_stall` counts every event type. The whole line goes, because a `Q="…" &&` assignment carries the question too (mutation B proved it: only that shape leaked).
  
  Answered from the "not yet known" list: nothing in protocol/transitions/renders/hooks.toml, the skills or the scripts reads `bash_command.command`. quiz_capture.py persists nothing else to the ledger: the vault, a counts-only `quiz_bank_generated`, and warnings carrying lens + source (never the answer) that go to the transcript.
  
  Proven by tests/test_quiz_stage_stays_off_the_ledger.py (hook_e2e, every Bash PostToolUse hook from hooks.json, real ledger + mock daemon). Not proven: a live run. The full suite has not run, and the README coverage badge (89%) was rewritten by post-commit from the 2026-10-20 .coverage DB, not measured on this tree.
