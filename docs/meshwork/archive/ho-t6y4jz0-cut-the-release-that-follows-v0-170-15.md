---
id: ho-t6y4jz0
title: Cut the release that follows v0.170.15
status: done
category: release
verify: contains CHANGELOG.md /## \[0\.(170\.(1[6-9]|[2-9][0-9])|(17[1-9]|1[89][0-9])\.[0-9]+)\] - 2026-/
docs:
  - CLAUDE.md#cutting-a-release
seq: 15
created: 2026-10-20T20:30Z
needs: [ho-rd651pw]
---

Jon, 2026-10-20, this session: "when you're done, cut a new release of holtz,
with release notes in the same style as last time".

"Done" is this session's work: ho-rd651pw (the sahjhan pin move off 0.28.0 and
item 39's config-fault half). The notes follow v0.170.15's: diffed against
v0.170.15, every claim checked against the tree, a known-gaps section, and
published as the release PR's merge-commit body via `gh pr merge --body-file`
with no trailers. The PR description carries the attribution line.

Steps are CLAUDE.md's "Cutting a Release": pre-release check, changelog via
`scripts/generate-changelog.py --write`, release PR dev → main, CI green on the
PR, merge, and the release Action tags it. Push over HTTPS with gh as the
credential helper; SSH to origin is refused from this machine.

## log
- 2026-10-20T20:30Z created
- 2026-10-20T21:58Z open→doing — claimed by claude (78999082-3418-4c6e-8577-2c5fcaa9b10e)
- 2026-10-20T21:58Z doing→done — verify exit 0 @ 253060a+1

## comments
- 2026-10-20T21:58Z [claude (78999082-3418-4c6e-8577-2c5fcaa9b10e)] Released v0.170.16: PR #88 (CI 39500547333 pull_request + 39500530325 push, both success at 253060a), merge 32d6e19, tag v0.170.16 at 32d6e19, Release workflow 39504568028 success, release marked Latest; its body equals the drafted notes (diff -B clean). Release gate: scripts/pre-release-check.sh at 253060a, ALL PASSED 10/10, full suite 3278 passed + 8 skipped = badge 3286, 0 FAILED/ERROR, coverage 89.94%. Notes claims driven or read: the stranded-run block captured from both hooks against a ledger init'd with v0.170.15's enforcement/ on the 0.28.2 engine; refused-vs-warned tools from hooks/hooks.json; the 30-minute live window from is_enforcement_fresh and protocol_tracker's last_sahjhan_cmd stamp. Not driven: the skill's start-fresh path against a stranded ledger, so the notes do not promise it.
