---
id: ho-ky1v1md
title: Decide whether a changed README widens an affected suite run
status: blocked
category: fixes
parent: ho-tk3yh0c
verify: contains tests/test_verify_suite.py /def test_[a-z0-9_]*readme/
docs:
  - docs/design/suite-evidence.md
seq: 42
created: 2026-12-25T00:49Z
blocked-reason: a question for the director
director-question: "When only a README changed, should an affected suite run stay narrow? In tqdm run 2 that was 100 of the 132 full runs still left. Suggested: leave a changed .md or .rst out unless a test file names it or the graph has a tests edge to it; the full run at each iteration boundary still covers it. The alternative is to keep running everything."
---

100 of the 132 `affected` runs that would still widen to the full suite in tqdm run 2
do so because a README changed: `.meta/.readme.rst` 64 times, `README.rst` 36
(replayed from the ledger, ho-eyqqmc0). No `tests` edge covers a README, and the
rule is that a file nobody can account for widens the run.

Prose can matter to a suite: a doctest over `*.rst`, a test that reads the README, a
build that reads it as the long description. So leaving it out is a trade, not a fix,
and `iteration_boundary` still demands a full run every few fixes.

Options:
- A changed `.md` or `.rst` file is left out of the selection unless the graph has a
  `tests` edge to it. Saves about half of the full runs left.
- The same, but only when no test file names the changed file.
- Leave it. An agent can add the edge.

Done when the choice is made and a test in tests/test_verify_suite.py holds it.

## log
- 2026-12-25T00:49Z created
- 2026-12-25T00:49Z open→blocked — a question for the director: When only a README changed, should an affected suite run stay narrow? In tqdm run 2 that was 100 of the 132 full runs still left. Suggested: leave a changed .md or .rst out unless a test file names it or the graph has a tests edge to it; the full run at each iteration boundary still covers it. The alternative is to keep running everything.
