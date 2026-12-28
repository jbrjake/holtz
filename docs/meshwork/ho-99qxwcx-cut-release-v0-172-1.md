---
id: ho-99qxwcx
title: Cut release v0.172.1
status: doing
category: release
verify: contains CHANGELOG.md /## \[0\.172\.1\] - 20[0-9][0-9]-/
docs:
  - CLAUDE.md#cutting-a-release
seq: 2
created: 2026-12-28T21:06Z
needs: [ho-yrzvm7s]
claimed-by: claude (a87c4f5d-1ffb-43b6-97cd-942b7c863bdd)
---

Owner, 2026-12-28, in session, asked whether to cut the release with the drafted notes
and close GitHub #90 and #91 once it is out: "i'm good with the notes, release and
close the issues".

Steps are CLAUDE.md's "Cutting a Release": changelog, pre-release check, release PR
dev → main, CI green on the PR, merge with the approved notes as the merge-commit body
(`gh pr merge --body-file`, no trailers), and the release Action tags it. Then close
#90 and #91.

The end-to-end run (ho-nkq5p22) needs this release.

## log
- 2026-12-28T21:06Z created
- 2026-12-28T21:06Z open→doing — claimed by claude (a87c4f5d-1ffb-43b6-97cd-942b7c863bdd)
