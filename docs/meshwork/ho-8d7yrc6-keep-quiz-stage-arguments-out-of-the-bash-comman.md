---
id: ho-8d7yrc6
title: Keep quiz_stage arguments out of the bash_command ledger events
category: fixes
seq: 13
parent: "ho-z4x8jgy"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f2-quiz-answers-reach-the-ledger-and-the-transcripts
verify: "all(exists tests/test_quiz_stage_stays_off_the_ledger.py, contains tests/test_quiz_stage_stays_off_the_ledger.py /def test_/)"
status: open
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
