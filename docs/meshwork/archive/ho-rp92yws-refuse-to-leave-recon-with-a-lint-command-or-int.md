---
id: ho-rp92yws
title: Refuse to leave recon with a lint command or interpreter that cannot run
status: done
category: fixes
verify: "all(contains enforcement/transitions.toml /run_lint\\.py\" --can-run/, contains tests/test_recorded_toolchain.py /class TestReconTriesIt/)"
docs:
  - docs/ARCHITECTURE.md#the-lint-gates
seq: 66
created: 2026-12-28T18:49Z
---

Owner, 2026-12-28, in session, asked whether the end of recon should check that the
recorded lint command runs: "do as you desire on the recon thing, then yes push to
dev and draft release notes for me to review".

`toolchain_recorded` counts only when recorded in recon. A lint command that cannot
start, or is too slow for its gate, was found at the first lens completion, after
hours of fixing, when nothing can correct it. The same goes for a recorded
interpreter that has no pytest or is a shim script: no `suite_green` is ever
recorded, so no fix commits.

`recon_complete` runs the recorded lint command once and refuses if it does not
start or is too slow. Lint errors pass there: the gates after it ask for those to be
fixed. A recorded interpreter path has to be one the suite courier accepts, and has
to run pytest. `python3` is not checked, so a project without pytest can still be
audited.

## log
- 2026-12-28T18:49Z created
- 2026-12-28T18:51Z open→doing — claimed by claude (a87c4f5d-1ffb-43b6-97cd-942b7c863bdd)
- 2026-12-28T18:56Z doing→done — verify exit 0 @ 2addab9+12
