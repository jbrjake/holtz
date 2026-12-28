---
id: ho-6af68my
title: Count only the caller's own edits in the source-edit warnings
status: open
category: fixes
needs: [ho-6ebhdk5]
parent: ho-zbavnmz
discovered-from: ho-674jc92
verify: contains tests/test_deny_message_quality.py /def test_[a-z0-9_]*own_edits/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f21-messages-say-blocked-when-nothing-is-blocked
seq: 60
created: 2026-12-25T06:08Z
---

Two warnings count `source_edit` events since the last transition, whoever made
them (`enforcement/hooks.toml`, "Edit Accumulation Warning" and the
`fix_loop_stall` monitor). With several fix subagents at work, each is shown the
sum. Over 2,500 of them in tqdm run 2, many to agents that had edited nothing.

Waits on the ask to sahjhan for a field filter on
`event_count_since_last_transition`. Then: an optional `agent_id` on
`[events.source_edit]`, `post_tool_hook.py` records it from the hook event, and
both rules filter on it. `source_edit` is written with `sahjhan event`, so the
field is as forgeable as the event; only warnings read it.

Done when one agent's edits do not raise the count another agent is shown.

## log
- 2026-12-25T06:08Z created
