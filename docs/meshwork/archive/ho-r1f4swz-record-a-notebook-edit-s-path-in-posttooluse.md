---
id: ho-r1f4swz
title: Record a notebook edit's path in PostToolUse
category: fixes
seq: 121
discovered-from: ho-m1kkzqp
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w28--items-12--16-readme-contradiction-then-the-changelog
verify: "all(contains enforcement/hooks/post_tool_hook.py /write_target\\(tool_input\\)/, contains tests/test_hook_eval_reply.py /def test_both_pass_a_notebook_edit_s_file/)"
status: done
created: 2026-11-17T23:28Z
---
From ho-m1kkzqp's decision (2026-11-17). `post_tool_hook.py` reads
`tool_input["file_path"]` alone, so a NotebookEdit reaches PostToolUse
`hook eval` with no `--file`; NotebookEdit sends `notebook_path`. Read it as
PreToolUse's `_write_target()` does. A hook_e2e test, RED first.

## log
- 2026-11-17T23:28Z created
- 2026-11-17T23:29Z open→doing — claimed by claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)
- 2026-11-17T23:36Z doing→done — verify exit 0 @ 8d982e5+1

## comments
- 2026-11-17T23:31Z [claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)] Verify replaced by its author (this session) before closing: the first one guessed the fix would name notebook_path inside post_tool_hook.py; the fix moves pre_tool_hook's _write_target into _common.write_target and both hooks call it, so the verify now checks that call and the subprocess test.
