---
id: ho-earbrhv
title: Run the test that reads a changed README instead of the whole suite
status: done
category: fixes
parent: ho-tk3yh0c
verify: contains tests/test_verify_suite.py /def test_[a-z0-9_]*readme_runs_the_test/
docs:
  - docs/design/suite-evidence.md
seq: 42
created: 2026-12-25T02:17Z
blocked-reason:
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
- 2026-12-25T02:57Z blocked→open — director answered
- 2026-12-25T02:57Z open→doing — claimed by claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)
- 2026-12-25T02:59Z doing→done — verify exit 0 @ 6f910b1+6

## comments
- 2026-12-25T02:57Z [claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)] director, asked "When a test file names a changed README, may an affected run include just that test instead of the whole suite? Your ruling runs everything in that case. On tqdm run 2, with the sweeps' links applied, 146 of 208 runs would narrow instead of 107. Suggested: yes; the full run at each iteration boundary still covers it.": "yeah it can run just that test"
- 2026-12-25T02:59Z [claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)] RULED (Jon, 2026-12-24, in session). Asked "when a test file names the changed README, may the run include just that test instead of the whole suite?", with the suggestion yes, his words: "yeah it can run just that test". Built. A helper or a `conftest.py` that names the README still widens, since any test may use what it reads, and so do pytest options that collect prose. Replayed on tqdm run 2 with the sweeps' links in the graph: 146 of 208 `affected` runs narrow, up from 107.
