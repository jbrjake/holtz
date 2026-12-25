---
id: ho-zj39yj6
title: Let an audit finalize without waiting on a GitHub issue
category: fixes
parent: ho-96d8n26
seq: 52
relates: [ho-mprnsxf]
verify: contains enforcement/events.toml /submitted\|no_new_patterns\|declined_by_user\|staged/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f15-finalize-waits-for-a-person
status: done
created: 2026-12-23T18:06Z
---
`finalize` needs `pattern_contribution_complete`. The protocol's Tier 3 stages
the pattern files for the user, and the event has no outcome for it. `gh` cannot
verify certificates in the sandbox holtz arms. tqdm run 2 sat converged for 10 h
51 min over this.

Open, the owner's call: a `staged` outcome that lets the run finish and names the
files in the last message (this verify assumes it), or moving Step 18 after
`finalize`.

Done when a converged run with new patterns and no working `gh` reaches
`finalized` without a question.

## log
- 2026-12-23T18:06Z created
- 2026-12-25T05:42Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-25T05:42Z doing→done — verify exit 0 @ 392ca5c+11

## comments
- 2026-12-25T05:26Z [claude (cab6a435-0819-4f94-abd6-012c3cb511f6)] Owner, 2026-12-25, in session: chose "Add a 'staged' outcome (Recommended)": "Holtz writes the scrubbed pattern files and a draft PR body to docs/holtz/pattern-submissions/, records 'staged', finalizes, and names the files in its last message. You submit them whenever you like, or never."
