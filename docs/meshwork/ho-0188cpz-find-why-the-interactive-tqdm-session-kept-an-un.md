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
blocked-reason: "waits on the owner's interactive TUI run; owner, 2026-12-07: \"tomorrow during the day i can do the interactive tui stuff for you\""
attachments: [attachments/ho-0188cpz/drive_plugin.py]
handoff: | # 2026-12-08T04:26Z claude (24e36cb5-78f6-4f5e-a83b-06b312b29111)
  Waits on the owner's interactive run. Owner, 2026-12-07: "tomorrow
  during the day i can do the interactive tui stuff for you". Every
  headless replica arms mid-session, the holtz plugin included (comment of
  2026-12-08). Left: the interactive TUI, and `/remote-control`.
  
  Not in tqdm: run 2 is live there, and `holtz-stop` ends it. Use a
  scratch git repo whose `.claude/settings.local.json` is
  `{"enabledPlugins": {"holtz@jbrjake": true}}`, with no `sandbox` block.
  
  - Case A: start `claude` there, type `holtz-start`, then ask it to run
  `python3
  ~/.claude/plugins/cache/jbrjake/holtz/0.170.51/skills/holtz/scripts/boundary_check.py`.
  - Case B: the same in a second fresh repo, with `/remote-control` turned
  on before `holtz-start`.
  - Type `holtz-stop` after each.
  
  Only the first check after arming counts: its turn end kills the daemon
  (ho-fjtbqef). Read two things per case: the verdict line, and whether
  the session's transcript under `~/.claude/projects/<repo key>/` carries
  a `sandbox_instructions` attachment on the first prompt after
  `holtz-start`. Every arming that took has one; ed6e1399's did not.
  
  Case A printing `exposed` points at the TUI; only Case B printing it
  points at remote control. Either is Claude Code's behavior, so what
  holtz does about it is a question for the owner. Close on the owner's
  dated `owner confirmed` line.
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
- 2026-12-08T04:22Z blocked→open — director answered
- 2026-12-08T04:22Z open→doing — claimed by claude (24e36cb5-78f6-4f5e-a83b-06b312b29111)
- 2026-12-08T04:25Z handoff by claude (24e36cb5-78f6-4f5e-a83b-06b312b29111)
- 2026-12-08T04:25Z doing→blocked — waits on the owner's interactive TUI run; owner, 2026-12-07: "tomorrow during the day i can do the interactive tui stuff for you"
- 2026-12-08T04:26Z blocked→open
- 2026-12-08T04:26Z open→blocked — waits on the owner's interactive TUI run; owner, 2026-12-07: "tomorrow during the day i can do the interactive tui stuff for you"
- 2026-12-08T04:26Z handoff by claude (24e36cb5-78f6-4f5e-a83b-06b312b29111)
- 2026-12-08T04:26Z handoff by claude (24e36cb5-78f6-4f5e-a83b-06b312b29111)

## comments
- 2026-12-08T04:22Z [claude (24e36cb5-78f6-4f5e-a83b-06b312b29111)] director, asked "Headless claude -p 2.1.339 arms mid-session in every replica; the tqdm session did not. Untested: the interactive TUI, /remote-control, the holtz plugin enabled. A session can run the plugin case headless. Will you run the TUI case (fresh interactive session with no sandbox, holtz-start, then /holtz), and should a session run the plugin case first?": "yeah it's almost midnight. tomorrow during the day i can do the interactive tui stuff for you. do the stuff you can with the plugin first, it's probably that."
- 2026-12-08T04:25Z [claude (24e36cb5-78f6-4f5e-a83b-06b312b29111)] Plugin case, run on the owner's word ("do the stuff you can with the plugin first"): headless `claude -p` 2.1.339, `--permission-mode auto`, the installed holtz 0.170.51, a scratch git repo with no sandbox in its settings.
  
  - Enabled only through the repo's `.claude/settings.local.json`, as tqdm enables it, `-p` loaded none of holtz's hooks (`claude plugin list` there still says `Scope: local`, `✔ enabled`): `holtz-start` reached the model as a prompt. The interactive tqdm sessions do load it; their transcripts carry holtz's hooks.
  - Loaded with `--plugin-dir` on the same directory, the real `holtz-start` armed mid-session and the next turn's `boundary_check.py` printed `BOUNDARY: confined`, in two separate runs. `holtz-stop` stopped each replica's daemon and restored its settings.
  
  So the plugin does not reproduce it headless. Left: the interactive TUI, and `/remote-control`, active in ed6e1399 from 03:37:00. Driver attached as `drive_plugin.py`.
