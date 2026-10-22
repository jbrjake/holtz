---
id: ho-z4x8jgy
title: Fix what killed the tqdm run-1 audit on v0.170.16
category: functional
seq: 10
relates: [ho-nkq5p22]
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#tqdm-run-1-on-v017016-postmortem
status: open
created: 2026-10-22T18:05Z
verify: docs/meshwork/meshwork q "SELECT live_children FROM graph WHERE id = 'ho-z4x8jgy'" --json | grep -q '"rows":\[\[0\]\]'
---
The first audit on v0.170.16 (tqdm @ `35a6ee9`, macOS, 2026-10-20
22:00–23:13Z) reached Steps 6–8 and can never converge. Its ledger holds 23
`protocol_violation` events, none from a write outside sahjhan, and
`no_violations` gates `set complete perspective` and `converge`. The
postmortem carries the evidence; each child is one failure from it.

- **F1, fatal.** Render and manifest seal are not atomic against concurrent
  writers or against `manifest verify`. The engine half is an ask to sahjhan;
  the holtz half waits on it. Two rulings follow from it.
- **F2.** Quiz answers reach the `cat`-able ledger through `bash_command`, and
  persist in the generation subagent's transcript.
- **F3, F4.** Guard misparses that blocked reads and probe scripts.
- **F5, F6, F7.** Harness interactions: Justine's `SUMMARY.md` refused,
  `$CLAUDE_PLUGIN_ROOT` empty in the agent's Bash, Stop-hook busy-waiting.
- **F8, F9.** Every Read and Write recorded twice; STATUS mislabels the
  project.

ho-nkq5p22's next attempt needs the F1 and F2 fixes: a run that uses parallel
subagents, or one agent's parallel tool calls, dies the same way without F1.

Closes when no child is live.

## log
- 2026-10-22T18:05Z created
