---
id: ho-vdpxp8r
title: Move the store to meshwork v0.6.0
status: done
category: tooling
verify: "all(contains .meshwork-version v0.6.0, contains docs/meshwork/ho-z4x8jgy-fix-what-killed-the-tqdm-run-1-audit-on-v0-170-1.md /^verify: children done$/, lacks docs/meshwork/ho-z4x8jgy-fix-what-killed-the-tqdm-run-1-audit-on-v0-170-1.md /meshwork q/)"
docs:
  - https://github.com/jbrjake/meshwork/blob/v0.6.0/docs/release-notes/RELEASE-NOTES-v0.6.0.md
seq: 5
created: 2026-12-07T23:28Z
relates: [ho-z4x8jgy]
---

The plugin is at meshwork 0.6.0; this repo was pinned to v0.5.3. The 0.6.0
plugin's session-start hook moved `.meshwork-version` to v0.6.0 and found
`docs/meshwork/meshwork` already byte-identical to the canonical shim.

What the move leaves to land, per the plugin's `references/migrate.md`:

- Commit `.meshwork-version` on its own, apart from any store change.
- Recast the store's one legacy shell verify (`lint` code `verify-shell`):
  ho-z4x8jgy pipes `meshwork q … --json | grep -q` to ask whether any child
  is live. 0.6.0's `children done` predicate says that in the DSL. The
  recast lands in a store-only commit.

No per-repo prime hook, no root shim, no vendored skill copy, and no
version-pinned permission rule exists in `.claude/settings.json`,
`.claude/settings.local.json`, or the user-level settings.

Closes when the pin reads v0.6.0 and ho-z4x8jgy's verify is `children done`.

## log
- 2026-12-07T23:28Z created
- 2026-12-07T23:28Z open→doing — claimed by claude (8af0e19b-0def-4e9e-825c-bb1af3d03c50)
- 2026-12-07T23:29Z doing→done — verify exit 0 @ 0980128+4

## comments
- 2026-12-07T23:29Z [claude (8af0e19b-0def-4e9e-825c-bb1af3d03c50)] ho-z4x8jgy's verify recast from the shell pipe (meshwork q … live_children | grep -q '[[0]]') to `children done`. Both forms exit 1 on the same two live children, ho-183m4q8 and ho-whmfx2g. ho-nkq5p22 now relates to ho-83hj0mk and ho-whmfx2g, the links its prose already named (lint implicit-edge, new in 0.6.0); no needs edge is added, since the 2026-11-02 ruling removed the one to ho-83hj0mk.
- 2026-12-07T23:29Z [claude (8af0e19b-0def-4e9e-825c-bb1af3d03c50)] Correction to the comment above: implicit-edge is not new in 0.6.0. v0.5.3's lint reports it too (checked with ~/.meshwork/versions/v0.5.3/meshwork lint --explain implicit-edge). v0.5.3 also still counts `children done` as a legacy shell verify; the predicate is 0.6.0's, so the store needs the v0.6.0 pin to read it.
