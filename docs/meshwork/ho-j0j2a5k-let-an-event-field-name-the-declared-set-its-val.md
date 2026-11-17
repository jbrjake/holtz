---
id: ho-j0j2a5k
title: Let an event field name the declared set its values come from
category: asks
seq: 123
to: sahjhan
discovered-from: ho-95c2s4y
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w28--items-12--16-readme-contradiction-then-the-changelog
verify: contains docs/meshwork/ho-j0j2a5k-let-an-event-field-name-the-declared-set-its-val.md /^- 2026-\d\d-\d\d answered by sahjhan v\d+\.\d+\.\d+/
status: open
created: 2026-11-17T23:28Z
---
From holtz (sahjhan 0.28.3). holtz's `events.toml` declares
`[sets.perspective]` with the 13 lens names, and `finding`'s `perspective`
field has no `pattern`, so `sahjhan event finding --field
perspective=not-a-lens` exits 0 and the row lands with that value. No field
can reference a declared set, so the set decorates rather than validates.
Restating the 13 values as a pattern in each event that carries the field
would need 8+ copies kept in step.

**What would resolve it.** A field declaration can name a set, for example
`{ name = "perspective", type = "string", set = "perspective" }`, and an
event whose value is not a member is refused the way a pattern mismatch is.
The test: with that declaration, `event finding --field perspective=security`
lands and `--field perspective=not-a-lens` exits non-zero.

## log
- 2026-11-17T23:28Z created
