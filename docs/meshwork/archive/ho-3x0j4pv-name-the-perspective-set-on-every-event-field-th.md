---
id: ho-3x0j4pv
title: Name the perspective set on every event field that carries a lens
status: done
category: fixes
needs: [ho-k22fh14]
discovered-from: ho-j0j2a5k
verify: "all(lacks enforcement/events.toml /\\{ name = \"perspective\", type = \"string\" \\}/, lacks tests/test_merge_punchlists.py /def test_the_engine_admits_a_lens_that_is_not_one/)"
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w06--item-20-every-merged-finding-belongs-to-no-lens
seq: 12
created: 2026-12-07T23:50Z
---

Adopts ask ho-j0j2a5k, answered by sahjhan v0.29.0 (sahjhan#sj-j65t7j9).
Needs the v0.29.0 pin (ho-k22fh14): 0.28.3 parses `set` and ignores it.

Add `set = "perspective"` to the `perspective` field of the eight events
that carry it: `finding`, `iteration_complete`, `quiz_posed`,
`quiz_answered`, `quiz_failed`, `quiz_exhausted`, `quiz_exhausted_resolved`,
`lens_sweep_started`. A value outside `[sets.perspective]` is then refused
at the `event` call (exit 4, nothing appended, the message names the set).

`tests/test_merge_punchlists.py::test_the_engine_admits_a_lens_that_is_not_one`
pins the gap and turns RED when the set is named; rewrite it to assert the
refusal on every event that carries the field.

Text that states the gap as current, and becomes false:
- `skills/holtz/scripts/validate_punchlist.py` `pattern_alternatives`
  docstring: "no field can reference a declared `[sets.*]`, so … exits 0 and
  the row lands. The validator is the only thing refusing it."
- `enforcement/scripts/merge_punchlists.py` `DEFAULT_PERSPECTIVE` comment:
  the Holtz side "is read from the ledger" and the fallback yields "an
  obviously-wrong perspective". With the set named, the engine refuses
  `unspecified` at `_record`, so a row that reached the fallback is a
  refused re-file naming the finding.

Every writer that can reach the field writes a set member: the skill files
teach `{lens}`, `<lens>`, `{{current_perspective}}` or a literal member;
the merge writes Justine's validated `**Lens:**`. `lens_quiz.py` takes the
lens from the subagent's `LENS:` line, unchecked, but writes a quiz event only
for a lens the quiz bank has questions for: `select_questions` finds none for
a non-member, and the hook allows the stop before any write. The bank's
lenses are the registry's, which
`test_the_lens_registry_and_the_protocol_set_are_the_same_thirteen` holds
equal to the set. (Its `quiz_posed` write suppresses only `OSError` and
`TimeoutExpired`; a daemon refusal raises `RuntimeError`.)

## log
- 2026-12-07T23:50Z created
- 2026-12-07T23:50Z open→doing — claimed by claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)
- 2026-12-08T00:04Z doing→done — verify exit 0 @ b188ded+2
