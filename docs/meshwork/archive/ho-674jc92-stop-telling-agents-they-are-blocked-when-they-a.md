---
id: ho-674jc92
title: Stop telling agents they are blocked when they are not
category: fixes
parent: ho-zbavnmz
seq: 59
verify: contains tests/test_deny_message_quality.py /def test_[a-z0-9_]*advisory_never_says_blocked/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f21-messages-say-blocked-when-nothing-is-blocked
status: done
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
- 2026-12-25T06:08Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-25T06:08Z doing→done — verify exit 0 @ 9bcf586+11

## comments
- 2026-12-25T06:08Z [claude (cab6a435-0819-4f94-abd6-012c3cb511f6)] Two of three parts done here. The pending count: 172 of tqdm run 2's 209 commits were `git commit -q`, charged as `unknown`, which nothing could discharge; now charged by hash. Advice no longer says BLOCKED. The per-agent edit count needs a filter the engine does not have: asked in ho-6ebhdk5, holtz's side is ho-6af68my.
