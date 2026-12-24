---
id: ho-a3b69qz
title: "Judge a source write by the project the file is in, not by the session's cwd"
status: done
category: fixes
discovered-from: ho-jtwmp6a
verify: contains tests/test_bash_source_write_gate.py /def test_[a-z0-9_]*from_a_subdirectory/
docs:
  - docs/ARCHITECTURE.md#enforcement-hooks
seq: 17
created: 2026-12-24T17:16Z
---

`pre_tool_hook._tdd_gate_exempt` and `_bash_source_write_tdd_block` both take
the session's cwd for the project root. Two things follow when the session, or
a subagent, sits in a subdirectory during `fix_loop`:

- A source file anywhere else in the project is "outside the project tree", so
  the TDD gate is skipped. From `tests/`, an Edit to `src/a.py` needs no
  failing test.
- The path given to `hook eval --file` is relative to cwd, so from `tests/` the
  file `tests/test_a.py` arrives as `test_a.py`, `tests/**` does not match, and
  a test-file write is refused.

A fix subagent whose cwd is its linked worktree is also "outside" when it
writes the main worktree's source.

Rare in practice: 3 of about 30,000 tool calls in the tqdm transcripts ran from
a subdirectory. Found by reading while fixing the same mistake in the
managed-path guard (ho-jtwmp6a), where `_audit_roots` and `project_anchor` are
the pattern. The file's own working tree is the root its path is relative to;
a scratch clone is a different project and stays exempt.

Done when `hook_e2e` tests drive both hooks from a subdirectory: source refused
with no failing test, a test file allowed.

## log
- 2026-12-24T17:16Z created
- 2026-12-24T17:37Z open→doing — claimed by claude (7d870018-9648-49d5-b8c3-2dbd151b5426)
- 2026-12-24T17:51Z doing→done — verify exit 0 @ 50a2a5f+11
