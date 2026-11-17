---
id: ho-v3b4rqv
title: Rule on the quiz bank's copies in the generation subagent's transcript
category: rulings
labels: [owner-call]
seq: 125
parent: "ho-z4x8jgy"
relates: ["ho-8d7yrc6"]
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f2-quiz-answers-reach-the-ledger-and-the-transcripts
status: done
created: 2026-10-22T18:05Z
verify: contains docs/meshwork/ho-v3b4rqv-rule-on-the-quiz-bank-s-copies-in-the-generation.md /^- 2026-\d\d-\d\d owner ruled/
---
A candidate item, unruled. The ledger copy is its own fix task. The questions
and answers also persist where the orchestrator's Read tool can reach them: in
the generation subagent's transcript
(`~/.claude/projects/<project>/<session>/subagents/agent-*.jsonl`, 146 lines
carrying `--answer` on run-1), and in one persisted tool output under
`…/tool-results/` (70 lines). The sandbox refused the subagent's attempt to
delete that output. #73's threat model is temporal: after `/clear` the auditor
has to re-read the anchored source, and reading the transcript answers the
quiz without doing so.

The options include a PreToolUse deny on those paths for the length of the
audit, a sandbox read-deny written by `holtz-start`, or recording it as the
residual. Any harness fact gets checked against the installed binary before it
is relied on.

Closes on a dated line the owner appends to this file.

- 2026-11-17 owner ruled: delegated, "they seem like decisions you can make, some of them?" (session `6c8e018e`). Decided by the session: deny the orchestrator reads of subagent transcripts and persisted tool outputs during an audit; built as ho-ymzptjh.

## log
- 2026-10-22T18:05Z created
- 2026-11-17T23:28Z open→done — verify exit 0 @ 9ba246d+31
