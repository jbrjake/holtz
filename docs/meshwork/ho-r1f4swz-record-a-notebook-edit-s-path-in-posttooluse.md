---
id: ho-r1f4swz
title: Record a notebook edit's path in PostToolUse
category: fixes
seq: 121
discovered-from: ho-m1kkzqp
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w28--items-12--16-readme-contradiction-then-the-changelog
verify: contains enforcement/hooks/post_tool_hook.py /notebook_path/
status: open
created: 2026-11-17T23:28Z
---
From ho-m1kkzqp's decision (2026-11-17). `post_tool_hook.py` reads
`tool_input["file_path"]` alone, so a NotebookEdit reaches PostToolUse
`hook eval` with no `--file`; NotebookEdit sends `notebook_path`. Read it as
PreToolUse's `_write_target()` does. A hook_e2e test, RED first.

## log
- 2026-11-17T23:28Z created
