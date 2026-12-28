---
id: ho-yrzvm7s
title: Draft the release notes for v0.172.1
status: done
category: release
verify: exists docs/meshwork/attachments/ho-yrzvm7s/release-notes.md
docs:
  - CLAUDE.md#cutting-a-release
seq: 1
created: 2026-12-28T19:17Z
blocked-reason:
attachments: [attachments/ho-yrzvm7s/release-notes.md]
---

Owner, 2026-12-28, in session: "do as you desire on the recon thing, then yes push to
dev and draft release notes for me to review".

A draft only. It is RELEASE-NOTES-v0.172.1.md at the repo root, uncommitted, written
against v0.170.51 to the standard of that release's notes. Once the owner approves the
text it is attached here as `release-notes.md`, which is what the verify reads. Cutting
the release is separate work and needs its own instruction.

If a `feat:` or `fix:` lands first, the version moves, and with it the title, the two
table headers, the upgrading line and the Full Changelog link.

Checked against v0.170.51's own files (`git archive`) and this tree, not taken from
commit messages: the Bash table, every row run through both guards; the `docs/`-ignored
hash and the `PYTEST_ADDOPTS` green, reproduced on the old script and gone on the new;
the gates, events, renders and `impact_graph.py` commands, diffed. The figures from the
tqdm run are the postmortem's and the commits', not measured again.

On release, GitHub #90 and #91 are fixed. Closing them is the owner's word.

## log
- 2026-12-28T19:17Z created
- 2026-12-28T19:17Z open→blocked — a question for the director: Review the uncommitted draft RELEASE-NOTES-v0.172.1.md at the repo root. Approve it as it stands, or edit it in place and say so. Should the release then be cut with it, and GitHub #90 and #91 closed once it is out?
- 2026-12-28T21:06Z blocked→open — director answered
- 2026-12-28T21:06Z open→done — verify exit 0 @ 1852419+2

## comments
- 2026-12-28T21:06Z [claude (a87c4f5d-1ffb-43b6-97cd-942b7c863bdd)] director, asked "Review the uncommitted draft RELEASE-NOTES-v0.172.1.md at the repo root. Approve it as it stands, or edit it in place and say so. Should the release then be cut with it, and GitHub #90 and #91 closed once it is out?": "i'm good with the notes, release and close the issues"
