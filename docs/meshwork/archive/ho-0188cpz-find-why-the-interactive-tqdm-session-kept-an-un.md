---
id: ho-0188cpz
title: Find why the interactive tqdm session kept an unsandboxed shell after holtz-start armed it
category: fixes
parent: "ho-9sszgx6"
seq: 70
verify: contains docs/meshwork/ho-0188cpz-find-why-the-interactive-tqdm-session-kept-an-un.md /^- 2026-\d\d-\d\d owner confirmed/
docs:
  - skills/holtz/references/phase-recon.md#confirm-the-boundary-before-anything-else
status: done
created: 2026-12-08T04:19Z
blocked-reason: "waits on the owner's interactive TUI run; owner, 2026-12-07: \"tomorrow during the day i can do the interactive tui stuff for you\""
attachments: [attachments/ho-0188cpz/drive_plugin.py]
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

Also confined, in interactive 2.1.339 sessions the owner ran (comment of
2026-12-08T16:56Z): the TUI, `/remote-control` before any turn and mid-turn,
a Bash turn before arming, and `/holtz:holtz` as the probe, in ed6e1399's
order. A fresh clone of tqdm, with its `~/.claude/projects` directory removed,
confines in that order too (b60cfa86). The cause is not isolated.

Closes on a dated line the owner appends to this file.

- 2026-12-08 owner confirmed, in session, verbatim: "so maybe it was the tqdm ~/.claude/project left from previous runs. i deleted it, re-cloned tqdm, and this time it seems to be working."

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
- 2026-12-08T17:10Z blocked→done — verify exit 0 @ 714222c+1

## comments
- 2026-12-08T04:22Z [claude (24e36cb5-78f6-4f5e-a83b-06b312b29111)] director, asked "Headless claude -p 2.1.339 arms mid-session in every replica; the tqdm session did not. Untested: the interactive TUI, /remote-control, the holtz plugin enabled. A session can run the plugin case headless. Will you run the TUI case (fresh interactive session with no sandbox, holtz-start, then /holtz), and should a session run the plugin case first?": "yeah it's almost midnight. tomorrow during the day i can do the interactive tui stuff for you. do the stuff you can with the plugin first, it's probably that."
- 2026-12-08T04:25Z [claude (24e36cb5-78f6-4f5e-a83b-06b312b29111)] Plugin case, run on the owner's word ("do the stuff you can with the plugin first"): headless `claude -p` 2.1.339, `--permission-mode auto`, the installed holtz 0.170.51, a scratch git repo with no sandbox in its settings.
  
  - Enabled only through the repo's `.claude/settings.local.json`, as tqdm enables it, `-p` loaded none of holtz's hooks (`claude plugin list` there still says `Scope: local`, `✔ enabled`): `holtz-start` reached the model as a prompt. The interactive tqdm sessions do load it; their transcripts carry holtz's hooks.
  - Loaded with `--plugin-dir` on the same directory, the real `holtz-start` armed mid-session and the next turn's `boundary_check.py` printed `BOUNDARY: confined`, in two separate runs. `holtz-stop` stopped each replica's daemon and restored its settings.
  
  So the plugin does not reproduce it headless. Left: the interactive TUI, and `/remote-control`, active in ed6e1399 from 03:37:00. Driver attached as `drive_plugin.py`.
- 2026-12-08T16:56Z [claude (8dd7f6ff-fa2d-4374-9997-54ade57ba3bc)] The owner ran the interactive TUI cases, 2026-12-08: Claude Code 2.1.339, holtz 0.170.51 installed, a scratch git repo whose `.claude/settings.local.json` held only `enabledPlugins`, `--permission-mode auto`. Each case armed mid-session, carried a `sandbox_instructions` attachment on the first prompt after `holtz-start`, and printed `BOUNDARY: confined`:
  
  - 9d26a082: no remote control, no turn before arming. Armed 16:23:14Z, plain-prompt probe 16:31:25Z.
  - df6c627b: `/remote-control` active 16:32:13Z, before any turn. Armed 16:32:17Z, plain-prompt probe 16:32:22Z.
  - ec28a692: a Bash turn before arming (the probe, `no-daemon` at 16:39:46Z). Armed 16:39:54Z, plain-prompt probe 16:40:01Z.
  - 6c5b9992, in ed6e1399's order: `/holtz:holtz` turn first (16:52:46Z), remote control active mid-turn (16:52:52Z), armed 16:53:31Z, `/holtz:holtz` at 16:53:59Z ran the boundary check.
  
  The TUI, remote control (before any turn or mid-turn), a Bash turn before arming, and `/holtz:holtz` as the probe each confine. Not reproduced.
  
  Correction to the 04:25Z comment: a plugin enabled only through a project's `settings.local.json` loads from the second start in that path. The first start records the local-scope install in `~/.claude/plugins/installed_plugins.json` and loads nothing. Headless, in a fresh repo: start 1's init lists no holtz; start 2's lists holtz and runs its SessionStart hook. The first TUI start in the scratch repo (4d14a02a) did the same, and `holtz-start` reached the model as a prompt. `-p` is not why holtz's hooks were missing.
  
  Also checked: be6e916d, where `/plugin` installed holtz 0.170.51 at 03:36:07Z, is its own process; ed6e1399's SessionStart is `startup` at 03:36:11Z, not `clear`. `.claude/.cc-writes` is Claude Code's (the string is in the 2.1.339 binary), and the scratch repo has one too.
  
  Untested: tqdm's own folder, and that one process. ed6e1399 is the only observation of the failure; nothing probed the boundary after its second `holtz-start` at 03:40:08Z.
- 2026-12-08T17:10Z [claude (8dd7f6ff-fa2d-4374-9997-54ade57ba3bc)] Owner, 2026-12-08, in session, verbatim: "so maybe it was the tqdm ~/.claude/project left from previous runs. i deleted it, re-cloned tqdm, and this time it seems to be working."
  
  Read from session b60cfa86's transcript, in the fresh clone (cloned 17:05:45Z), in ed6e1399's order: `/plugin` installed holtz in d1224d6f (17:07:10Z); a new process started (SessionStart `startup`, 17:07:17Z); `/holtz:holtz` printed `BOUNDARY: no-daemon` (17:07:28Z); `holtz-start` armed (17:07:47Z); `/holtz:holtz` at 17:08:01Z carried `sandbox_instructions` and printed `BOUNDARY: confined`; `run_start` ran at 17:08:13Z in that same turn. Daemon pid 17725 holds `~/.holtz/run/a58bfbe8b6f3/daemon.sock`.
  
  The reset changed several things at once, so it does not isolate the cause:
  - `~/.claude/projects/-Users-jonr-Documents-3rd-party-code-tqdm` was deleted, and ed6e1399's transcript with it. What it showed is in this task's body and comments.
  - The checkout was re-cloned.
  - `/plugin` enabled holtz in `.claude/settings.json`. ed6e1399's checkout enabled it in `.claude/settings.local.json`, which this time did not exist until `holtz-start` created it (backup: `had_file: false`).
