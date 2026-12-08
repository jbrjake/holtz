---
id: ho-0mvwg8q
title: Make sahjhan's render and manifest seal atomic against concurrent writers and manifest verify
category: asks
seq: 11
parent: "ho-z4x8jgy"
to: sahjhan
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f1-concurrent-finding-writes-record-permanent-violations
status: done
created: 2026-10-22T18:05Z
verify: contains docs/meshwork/ho-0mvwg8q-make-sahjhan-s-render-and-manifest-seal-atomic-a.md /^- 2026-\d\d-\d\d answered by sahjhan v\d+\.\d+\.\d+/
---
From holtz (0.28.2, `9dbd149`). Every `sahjhan event` loads the manifest
(`src/cli/transition.rs:585`), appends, then saves the manifest
(`:425-433`). A `finding` also renders three files, each with a bare
`std::fs::write` (`src/render/engine.rs:458`), and saves again (`:452-463`).
The ledger `flock` (`src/ledger/chain.rs:168`) covers only the append, and
`manifest verify` (`src/cli/manifest_cmd.rs:38/99/138`) reads with no lock.
That allows two failures:

- a verify running beside a writer reads between a render and its seal;
- an event that renders nothing, but loaded the manifest before another
  process sealed, saves the old hashes back over that seal.

Holtz records each mismatch as a permanent `protocol_violation`. One audit on
0.28.2 recorded 23 with nothing written outside sahjhan and can never
converge. The ledger timing for both shapes is in the docs link, §F1. Holtz
writes an `event` on every tool call (`bash_command`, `file_read`,
`source_edit`): about 1,650 in that hour, alongside 201 findings.

These paths do the same load-modify-save: `authed_event.rs:68`,
`batch.rs:195/298`, `init.rs:195`, `render.rs:44-72`, `status.rs:334-392`,
`transition.rs:129-148`, `daemon/mod.rs:877`.

**What would resolve it.** Every path above holds one exclusive lock from its
manifest load to its last save, renders included, and `manifest verify` takes
the same lock shared. The test runs N concurrent `event` writers, some with
`on_event` renders and some without, with `manifest verify` looping beside
them. It asserts that verify never fails and that the final manifest matches
every rendered file.

- 2026-10-28 answered by sahjhan v0.28.3 (sahjhan#sj-1zq2xr5, fix `49277b9`,
  an ancestor of the `v0.28.3` tag)

## log
- 2026-10-22T18:05Z created
- 2026-10-28T17:17Z open→done — verify exit 0 @ 01b7511+3
