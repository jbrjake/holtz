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
handoff: |
  Filed 2026-10-22 from the tqdm run-1 postmortem (§F2). Nothing has been
  started.
  
  **Proven, from that run's ledger, not from any holtz test.** 74
  `bash_command` rows name `quiz_stage.py`, and 71 of them carry `--answer
  <text>`. The writer is `enforcement/hooks/post_tool_hook.py:92`, which
  returns `{"event_type": "bash_command", "fields": {"command": command}}`
  and records it through `sahjhan event` (stamped `agent:cli`).
  
  **Not yet known.**
  - Who consumes `bash_command`. Grep `ENFORCEMENT-CONTRACT.md`,
  `transitions.toml` and `protocol.toml` before changing the field's
  content.
  - Whether `quiz_capture.py` persists the arguments anywhere else, for
  example in its warnings or in fields of its own events.
  
  **Shape.** hook_e2e by subprocess: a `quiz_stage.py` PostToolUse event
  leaves no `--answer` text in the ledger. Run it RED on the unmodified
  hook first. If `post_tool_hook.py` turns out to call the daemon, rerun
  `bash scripts/hash-trusted-callers.sh` after editing it.
  
  **Scope.** This task does not depend on the umbrella's sahjhan ask. The
  copies in the subagent's transcript and tool-results belong to ruling
  ho-v3b4rqv; do not widen into them.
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
