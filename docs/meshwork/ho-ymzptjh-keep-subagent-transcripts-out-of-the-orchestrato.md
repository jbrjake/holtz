---
id: ho-ymzptjh
title: Keep subagent transcripts out of the orchestrator's reach during an audit
category: fixes
seq: 127
discovered-from: ho-v3b4rqv
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f2-quiz-answers-reach-the-ledger-and-the-transcripts
verify: contains tests/test_sahjhan_integration.py /class TestSubagentTranscriptsAreOutOfReach/
status: open
created: 2026-11-17T23:28Z
---
From ho-v3b4rqv's decision (2026-11-17). The quiz-generation subagent's
transcript (`~/.claude/projects/<project>/<session>/subagents/agent-*.jsonl`)
and persisted tool outputs (`…/tool-results/`) hold the quiz bank's
questions and answers, and the orchestrator can read them, which answers the
quiz without re-reading the source (#73). Deny those reads during an audit:
for the file tools and for Bash. Check the paths against the installed
binary first, and whether `holtz-start`'s sandbox can carry a read-deny.

## log
- 2026-11-17T23:28Z created
