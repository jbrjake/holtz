---
id: ho-earbrhv
title: Run the test that reads a changed README instead of the whole suite
status: blocked
category: fixes
parent: ho-tk3yh0c
verify: contains tests/test_verify_suite.py /def test_[a-z0-9_]*readme_runs_the_test/
docs:
  - docs/design/suite-evidence.md
seq: 42
created: 2026-12-25T02:17Z
blocked-reason: a question for the director
director-question: "When a test file names a changed README, may an affected run include just that test instead of the whole suite? Your ruling runs everything in that case. On tqdm run 2, with the sweeps' links applied, 146 of 208 runs would narrow instead of 107. Suggested: yes; the full run at each iteration boundary still covers it."
---

A changed README that a test may read widens an `affected` run to the full suite
(`_a_test_may_read` in `enforcement/scripts/verify_suite.py`), as the owner ruled on
ho-ky1v1md: "yes." When what names it is a test file, that file could be run instead, the way
a `tests` link already works. When a helper or a `conftest.py` names it, nobody knows
which tests read it, so the run would still widen.

Replayed on tqdm run 2 with the links its sweeps proposed in the graph: 146 of 208
`affected` runs would narrow instead of 107. Without the links it is 87 instead of 76,
which is why ho-ky1v1md's comment called it not worth a ruling.

It tests less than the ruling allows, so it is a question. The risk is a test that
reads the README by a path it builds and never spells out; the full run at each
iteration boundary covers that.

## log
- 2026-12-25T02:17Z created
- 2026-12-25T02:17Z open→blocked — a question for the director: When a test file names a changed README, may an affected run include just that test instead of the whole suite? Your ruling runs everything in that case. On tqdm run 2, with the sweeps' links applied, 146 of 208 runs would narrow instead of 107. Suggested: yes; the full run at each iteration boundary still covers it.
