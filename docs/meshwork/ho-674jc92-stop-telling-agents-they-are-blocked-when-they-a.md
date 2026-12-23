---
id: ho-674jc92
title: Stop telling agents they are blocked when they are not
category: fixes
parent: ho-ws1mcvk
seq: 59
verify: contains tests/test_deny_message_quality.py /def test_[a-z0-9_]*advisory_never_says_blocked/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f21-messages-say-blocked-when-nothing-is-blocked
status: open
created: 2026-12-23T18:06Z
---
Three advisory messages that tqdm run 2's notes tell later windows to ignore:

- "BLOCKED: N unregistered commits … fix_commit required"
  (`_protocol_cache.py:1076`), over 1,300 times on calls that ran. A fixer cannot
  act on it: it is told to run no transition.
- "N source edits since last state transition" (`hooks.toml:105`, `:125`), over
  2,500 times, counting every agent's edits.
- "N pending commits" in the primer, which rose from 2 to 171 with every fix
  registered. Cause not located; `protocol_tracker.py:286` is meant to discharge
  rebased commits.

Done when an advisory never says BLOCKED, the edit count is the caller's own, and
the pending count returns to 0 when every commit is registered.

## log
- 2026-12-23T18:06Z created
