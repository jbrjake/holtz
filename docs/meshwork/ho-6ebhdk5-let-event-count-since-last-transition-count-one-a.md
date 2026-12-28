---
id: ho-6ebhdk5
title: Let event_count_since_last_transition count one agent's events
status: open
category: asks
to: sahjhan
verify: contains tests/test_sahjhan_integration.py /def test_[a-z0-9_]*event_count_filter/
docs:
  - docs/ARCHITECTURE.md#enforcement-hooks
seq: 901
created: 2026-12-25T06:08Z
---

From holtz (sahjhan 0.29.2). `event_count_since_last_transition` counts every
agent's events, in a `[hooks.check]` (`src/hooks/eval.rs:430`) and in a
`[monitors.trigger]` (`:596`). Holtz warns an agent that has made many
`source_edit`s without a commit. With several fix subagents at work, the count is
all of theirs. In tqdm run 2 the two warnings came up over 2,500 times, many of
them to agents that had edited nothing, and the run's notes told later windows to
ignore them.

`HookCheck` and `MonitorTrigger` have `event_types` and no field filter. A
`[hooks.gate]` has one: holtz's TDD gate uses
`filter = { agent_id = "{{agent_id}}" }`, and `hook eval` takes `--agent-id`.

**What would resolve it.** Both take the same `filter`, matched against the
event's fields, with `{{agent_id}}` bound to `--agent-id`. An absent filter counts
everything, as now.

**Effect on holtz.** Holtz would record `agent_id` on `source_edit` and set the
filter on both. That is ours to do and is a task here.

Done, for holtz, when under holtz's config one agent's edits do not raise the
count another agent is shown.

## log
- 2026-12-25T06:08Z created
