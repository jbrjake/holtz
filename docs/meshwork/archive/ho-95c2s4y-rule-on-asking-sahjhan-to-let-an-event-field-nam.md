---
id: ho-95c2s4y
title: Rule on asking sahjhan to let an event field name its declared set
category: rulings
labels: [owner-call]
seq: 150
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w06--item-20-every-merged-finding-belongs-to-no-lens
status: done
created: 2026-10-20T19:35Z
verify: contains docs/meshwork/ho-95c2s4y-rule-on-asking-sahjhan-to-let-an-event-field-nam.md /^- 2026-\d\d-\d\d owner ruled/
---
W06's V8, measured on the pinned engine: `sahjhan event finding --field
perspective=not-a-lens` exits 0 and the row lands with that value.
`events.toml` gives `perspective` no `pattern` while `reachability` right below
it has one, and no field can reference a declared `[sets.*]` — so
`[sets.perspective]` decorates rather than validates.

Closing it holtz-side means restating the 13 values in 8+ places; closing it
properly means letting a field name its set, which is an engine change.
Justine's side is already closed by `f21620e`; this is the Holtz side, which
the merge reads back from the ledger.

Closes on a dated line the owner appends to this file; an ask becomes a
`--to sahjhan` task.

- 2026-11-17 owner ruled: delegated, "they seem like decisions you can make, some of them?" (session `6c8e018e`). Decided by the session: ask sahjhan to let a field name its declared set; filed as ho-j0j2a5k to sahjhan.

## log
- 2026-10-20T19:35Z created
- 2026-11-17T23:28Z open→done — verify exit 0 @ 9ba246d+27
