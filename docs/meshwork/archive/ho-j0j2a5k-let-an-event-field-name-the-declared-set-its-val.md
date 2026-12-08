---
id: ho-j0j2a5k
title: Let an event field name the declared set its values come from
category: asks
seq: 0
to: sahjhan
discovered-from: ho-95c2s4y
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w28--items-12--16-readme-contradiction-then-the-changelog
verify: contains docs/meshwork/ho-j0j2a5k-let-an-event-field-name-the-declared-set-its-val.md /^- 2026-\d\d-\d\d answered by sahjhan v\d+\.\d+\.\d+/
status: done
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

- 2026-12-07 answered by sahjhan v0.29.0 (sahjhan#sj-j65t7j9, feature
  `f099b42`, an ancestor of the `v0.29.0` tag at `72f4204`). Rerun here on the
  published aarch64-darwin binary (checksum matches the release's SHA256SUMS)
  with a copy of holtz's `enforcement/` carrying `set = "perspective"` on its
  eight `perspective` fields: `--field perspective=security` exits 0, and
  `--field perspective=not-a-lens` exits 4 with `field 'perspective' value
  'not-a-lens' is not a member of set 'perspective' (component, …,
  observability)`. On 0.28.3 the same copy records both: it parses `set` and
  ignores it.

## log
- 2026-11-17T23:28Z created
- 2026-12-07T23:50Z open→done — verify exit 0 @ 709a242+4
