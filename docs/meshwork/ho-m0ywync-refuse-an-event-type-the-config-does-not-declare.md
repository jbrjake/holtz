---
id: ho-m0ywync
title: Refuse an event type the config does not declare in sahjhan event
status: open
category: asks
to: sahjhan
verify: contains tests/test_sahjhan_integration.py /def test_[a-z0-9_]*undeclared_event/
docs:
  - docs/ARCHITECTURE.md#enforcement-hooks
seq: 900
created: 2026-12-24T18:56Z
---

From holtz (sahjhan 0.29.2). `sahjhan event` records an event type that
`events.toml` does not declare, prints `recorded:` and exits 0. A misspelled
name therefore looks like a recorded fact. Reproduced with holtz's config,
after `init`:

| command | result |
|---|---|
| `event hardening_completed --field finding_id=BH-001` | `recorded: hardening_completed`, exit 0 |
| `event hardening_complete --field finding_id=BH-001` | `missing field 'project'`, exit 4 |

The first is a typo of the second. It skips field validation as well, and the
gate that wanted `hardening_complete` refuses later, with nothing pointing back
to the typo.

**This is a request to change deliberate behaviour, not a bug report.** The
comment in `cmd_event` (`src/cli/transition.rs:675-677`) says undefined types
are allowed through without field validation. The daemon already takes the other
side: `docs/hardening.md:75` says it rejects an undeclared type.

**What would resolve it.** `sahjhan event` refuses a type the config does not
declare, exits non-zero, appends nothing, and names the closest declared type if
there is one. If other consumers rely on the present behaviour, a setting in
`protocol.toml` that turns the refusal on would do as well.

**Effect on holtz.** None expected. No skill, hook or script records an
undeclared type. The tqdm ledger (20,564 events) holds only three, all the
engine's own: `genesis`, `state_transition`, `gate_attestation`. Holtz's
contract gate already catches a misspelled event in a skill file, so what is left
is an agent's own typo, which has not been seen in a real run.

**Not blocking.** Owner, 2026-12-24, asked whether to file this: "yes, but it
shouldn't block us". No holtz task or release waits on it.

On adoption, holtz adds the test its `verify:` names: an undeclared event type
is refused under holtz's config and leaves the ledger unchanged.

## log
- 2026-12-24T18:56Z created
