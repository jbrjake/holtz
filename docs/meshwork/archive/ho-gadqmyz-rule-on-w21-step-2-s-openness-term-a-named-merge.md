---
id: ho-gadqmyz
title: "Rule on W21 step 2's openness term — a named merge_target_open query, or inline"
category: rulings
labels: [owner-call]
seq: 170
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w21--item-9-merge_finding-has-no-relatedness-or-severity-constraint
status: done
created: 2026-10-20T19:35Z
verify: contains docs/meshwork/ho-gadqmyz-rule-on-w21-step-2-s-openness-term-a-named-merge.md /^- 2026-\d\d-\d\d owner ruled/
---
W21's step 2 says "reuse the existing `item_open` predicate for the openness
term". That mechanism does not exist: `item_open` is written against
`{{item_id}}`, the openness needed is the target's (`{{merged_into}}`), and a
named-query gate resolves `queries.<name>.sql` and interpolates its own
transition's vars (`sahjhan/src/gates/query.rs`, `resolve_gate_sql` feeding
`eval_query_gate`). There is no argument rebinding and no query-in-query.

It shipped spelled inline as the two `NOT IN`s, which `all_findings_closed`
and the three `open_*_findings` predicates already do. The unit raised it
rather than decided it: if the intent was a new named query
(`merge_target_open`) consumed by both `merge_finding` seats, it is a rename.

Closes on a dated line the owner appends to this file.

- 2026-11-17 owner ruled: delegated, "they seem like decisions you can make, some of them?" (session `6c8e018e`). Decided by the session: keep the openness term inline, spelled as all_findings_closed and the open_*_findings predicates spell theirs; no merge_target_open.

## log
- 2026-10-20T19:35Z created
- 2026-11-17T23:28Z open→done — verify exit 0 @ 9ba246d+22
