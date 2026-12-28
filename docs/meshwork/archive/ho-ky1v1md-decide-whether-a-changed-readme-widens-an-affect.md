---
id: ho-ky1v1md
title: Decide whether a changed README widens an affected suite run
status: done
category: fixes
parent: ho-tk3yh0c
verify: contains tests/test_verify_suite.py /def test_[a-z0-9_]*readme/
docs:
  - docs/design/suite-evidence.md
seq: 42
created: 2026-12-25T00:49Z
blocked-reason:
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
- 2026-12-25T01:39Z blocked→open — director answered
- 2026-12-25T01:39Z open→doing — claimed by claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)
- 2026-12-25T01:45Z doing→done — verify exit 0 @ 903902b+7

## comments
- 2026-12-25T01:39Z [claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)] director, asked "When only a README changed, should an affected suite run stay narrow? In tqdm run 2 that was 100 of the 132 full runs still left. Suggested: leave a changed .md or .rst out unless a test file names it or the graph has a tests edge to it; the full run at each iteration boundary still covers it. The alternative is to keep running everything.": "yes."
- 2026-12-25T01:39Z [claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)] RULED (Jon, 2026-12-24, in session). Asked "Should a suite run stay narrow when a README changed?", with the suggestion "yes, unless a test names the file or the impact graph links a test to it. The full run at each iteration boundary would still cover it." His word: "yes."
- 2026-12-25T01:45Z [claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)] Built as ruled: a changed README (`README`, `.readme`, with .md, .rst, .txt or nothing) is left out unless the graph links a test to it, which is then run, or a test may read it, which widens. "May read" is a Python file beside the project's tests naming it, a `conftest.py` globbing its kind, or pytest options that collect prose. A run where only a README changed still runs the full suite, since a selection of nothing is no evidence. Other prose still widens: the code may load it.
  
  It saves nothing on tqdm run 2. The figure the question rested on, "100 of the 132 full runs still left", counted the first unaccounted file of each run, and READMEs sort first. Those runs changed unlinked source files as well, and `tests/tests_readme.py`, which that run added on 2026-12-08, reads both READMEs. Running the naming test instead of the suite would narrow 11 more of 208; not built, and not worth a ruling.
