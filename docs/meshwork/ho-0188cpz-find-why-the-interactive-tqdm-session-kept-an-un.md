---
id: ho-0188cpz
title: Find why the interactive tqdm session kept an unsandboxed shell after holtz-start armed it
category: fixes
parent: "ho-9sszgx6"
seq: 70
verify: contains docs/meshwork/ho-0188cpz-find-why-the-interactive-tqdm-session-kept-an-un.md /^- 2026-\d\d-\d\d owner confirmed/
docs:
  - skills/holtz/references/phase-recon.md#confirm-the-boundary-before-anything-else
status: blocked
created: 2026-12-08T04:19Z
blocked-reason: a question for the director
director-question: "Headless claude -p 2.1.339 arms mid-session in every replica; the tqdm session did not. Untested: the interactive TUI, /remote-control, the holtz plugin enabled. A session can run the plugin case headless. Will you run the TUI case (fresh interactive session with no sandbox, holtz-start, then /holtz), and should a session run the plugin case first?"
---
Session ed6e1399 started at 03:36 with no sandbox in
`.claude/settings.local.json` (the backup says `had_sandbox: false`). It was
interactive, in `auto` permission mode, with `/remote-control` active from
03:37:00 and the holtz 0.170.51 plugin enabled. `holtz-start` at 03:39:15
wrote the sandbox block (`enabled`, `allowUnsandboxedCommands: false`,
`failIfUnavailable: true`, `denyWrite` on the plugin cache and
`~/.holtz/run/a58bfbe8b6f3`) and the subagent-transcript `Read` deny rule.
The next prompt (03:39:30, `/holtz:holtz`) carried no `sandbox_instructions`
attachment, and `boundary_check.py` at 03:39:33 connected: `BOUNDARY: exposed`.
A second `holtz-start` at 03:40:08 rewrote the same settings.

Ruled out, headless `claude -p` 2.1.339, a probe that writes into a `denyWrite`
directory and `connect()`s to a listening unix socket inside it:
- sandbox in settings at startup: both EPERM on both turns;
- settings written between turns by an outside process: turn 1 allowed and
  connected, turn 2 EPERM and EPERM;
- the same with holtz's `permissions.deny` rule beside the sandbox block;
- written by a project `UserPromptSubmit` hook that blocks its prompt, as
  `holtz-start` does;
- the same in `--permission-mode auto`.
Every one of those runs has a `sandbox_instructions` attachment on the first
prompt after arming.

Works: an interactive 2.1.339 session started with the sandbox already in its
settings loads it (c6c1da7f at 03:32:47, e7cd15c1 at 04:13:03 carry the
attachment), and run 2 went ahead after arming then restarting. Run 1
(2026-10-20, an older 2.1.x) armed mid-session and reached `confined`.

Untested differences: the interactive TUI, `/remote-control`, the holtz
plugin enabled. The plugin case can be run headless (`--plugin-dir`). The TUI
case is the owner's to run: sessions do not drive the TUI.

Closes on a dated line the owner appends to this file.

## log
- 2026-12-08T04:19Z created
- 2026-12-08T04:20Z open→blocked — a question for the director: Headless claude -p 2.1.339 arms mid-session in every replica; the tqdm session did not. Untested: the interactive TUI, /remote-control, the holtz plugin enabled. A session can run the plugin case headless. Will you run the TUI case (fresh interactive session with no sandbox, holtz-start, then /holtz), and should a session run the plugin case first?
