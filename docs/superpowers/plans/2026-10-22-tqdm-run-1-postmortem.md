# tqdm run-1 on v0.170.16: postmortem

Session `44b8f41c-3eac-432e-91ed-38abe4bd4726`, transcript and subagents under
`~/.claude/projects/-Users-jonr-Documents-3rd-party-code-tqdm/`. Run window
2026-10-20 22:00–23:13Z. Plugin 0.170.16, sahjhan 0.28.2, Claude Code
2.1.305, macOS, sandbox armed by `holtz-start`. Target: a fresh clone of tqdm
at `35a6ee9`, branch `holtz-audit`. Ledger: `docs/holtz/runs/1/ledger.jsonl`
in that checkout, 2,297 entries.

**Outcome.** The run reached the audit phase and can never converge. Its ledger
holds 23 `protocol_violation` events, and `no_violations` gates both
`set complete perspective` and `converge` (`enforcement/transitions.toml:542`,
`:609`). The orchestrator found 9 at 22:59Z, stopped, and asked how to
proceed; the question stayed open until the session was quit on 2026-10-22.
Agents still in flight recorded the other 14 by 23:07Z. No tracked tqdm file
changed and nothing was committed.

**What it produced first.** Recon Steps 0–4 (61 predictions), a 70-question
quiz bank (`quiz_bank_generated`, recorded by `hook:hooks/quiz_capture.py`),
`recon_complete`, then 201 `finding` and 139 `audit_claim` events. Justine
converged on her own with 72 items in `docs/holtz/justine/PUNCHLIST.md`.

The failures are F1–F9 below. F1 killed the run; F2 defeats #73; the rest cost
retries or wall-clock. Tracked as meshwork umbrella ho-z4x8jgy, one child per
failure.

## Timeline

All times UTC, 2026-10-20.

| Time | Event |
|---|---|
| 22:00 | `/holtz` invoked; `boundary_check.py` prints `BOUNDARY: no-daemon` |
| 22:06 | `holtz-start` typed (second try); `BOUNDARY: confined` |
| 22:07 | `run_start`; four recon subagents dispatched |
| 22:14–22:16 | eight `recon_finding` events from the orchestrator's own probes |
| 22:16–22:28 | the Stop hook blocks three turns; the orchestrator polls in `python3 -c "time.sleep"` loops |
| 22:32 | Steps 0–4 recorded; quiz generator and Justine dispatched |
| 22:46 | `recon_complete`, recon → audit |
| 22:46–22:48 | ten Step 6–8 subagents dispatched, each told to run `sahjhan event finding` itself (`docs/holtz/audit/AUDITOR-BRIEF.md:48`) |
| 22:50:19 | first `protocol_violation`, seq 967–969 |
| 22:59 | orchestrator counts 9 violations, stops, asks |
| 23:04–23:07 | 14 more from agents still running |

## F1 Concurrent finding writes record permanent violations

Fatal.

**The ledger.** Violations arrive in triples, one each for
`PUNCHLIST-ARCHIVE.md`, `PUNCHLIST.md` and `STATUS.md`. Those are the three
targets `renders.toml` re-renders on `finding`, `finding_resolved` and
`finding_deferred`. Every detail reads "managed file modified: expected X, got
Y". `bash_command` rows are written at PostToolUse, so each marks a command
that had already returned. The triples take two shapes:

- *A read between render and seal.* Seq 1153–1155 (22:51:57.283Z) landed
  64 ms after BH-122's `event finding` appended (seq 1151), and before that
  command returned (its PostToolUse row, seq 1156, is at 57.460). A violation
  row does not name the hook run that wrote it. The nearest command that
  `bash_guard` checks is a reader's `cat -n` (seq 1150); `bash_guard` skips
  sahjhan commands.
- *A seal overwritten.* At seq 967–969 (22:50:19.950Z) no finding writer was
  running: BH-214's command had already returned (its row, seq 963, is at
  19.248). The `bash_command` recorder for another command appended 37 ms
  after BH-214 did (seq 962, 19.082). Every `event` loads the manifest before
  it appends and saves it afterwards. A recorder that loaded before BH-214's
  render was sealed, and saved after, therefore puts the old hashes back, and
  the next verify (after the `sed` at seq 966) finds them. This explanation
  matches the timing but has not been reproduced.

`manifest verify` was clean at 22:57Z because later renders re-sealed the
files.

**Engine half (sahjhan 0.28.2).** `cmd_event` loads the manifest
(`src/cli/transition.rs:585`) before `record_and_render` (`:614`) appends. The
append holds an exclusive `flock` (`src/ledger/chain.rs:168`) only for as long
as it runs. `track_ledger_in_manifest` and `save_manifest` follow on every
event, whether it renders or not (`:425-433`). A `finding` then runs
`render_triggered`, which writes each target with a bare `std::fs::write`
(`src/render/engine.rs:458`), and saves again (`:452-463`). Neither render nor
seal holds a lock. Holtz's PostToolUse couriers write an `event` on every tool
call (`bash_command`, `file_read`, `source_edit`), about 1,650 in this run,
and each of those is a manifest load-modify-save. `manifest verify`
(`src/cli/manifest_cmd.rs:38/99/138`) reads with no lock. The other
load-modify-save sites are `authed_event.rs:68`, `batch.rs:195/298`,
`init.rs:195`, `render.rs:44-72`, `status.rs:334-392`,
`transition.rs:129-148` and `daemon/mod.rs:877`. `hook eval`'s auto-record
appends without touching the manifest (`src/cli/hooks_cmd.rs:195-205`).

**Plugin half.** `enforcement/hooks/bash_guard.py` runs after every Bash call.
It exempts only the caller's own sahjhan command (`:48`), runs
`manifest verify`, and records each mismatch as a `protocol_violation` from that
one unlocked sample (`:75-157`). `events.toml:259` defines the event as
"permanent — no resolution pathway". The de-duplication query
(`_recorded_violations`, `:105`) is itself check-then-act: seq 1935–1937 and
1939–1940 carry identical hashes, from two hooks that each queried before
either wrote.

**Serializing subagents would not have prevented it.** Six of the ten agents
issued parallel `sahjhan event finding` calls inside a single message. 8d sent
batches of 5, 5 and 11; 8c sent ten such messages, the first at 22:50:16Z,
three seconds before the first violation. One agent making ordinary parallel
tool calls opens the same window. So does any other agent's tool call,
because each one writes a `bash_command` or `file_read` event and so does a
manifest load-modify-save. Justine files nothing, yet every Bash call she made
wrote one of those events and ran `bash_guard`, and she reported its warning
in her final message.

**Why the orchestrator had subagents file directly.** SKILL.md's first
HARD-GATE says: "Record findings via Sahjhan IMMEDIATELY as you discover them —
`sahjhan event finding` for each item." `references/phase-audit.md:53` says
Step 7 subagents write findings to a temp file for the orchestrator to merge.
The orchestrator followed the HARD-GATE. Its brief guarded `impact-graph.json`
against lost updates (`AUDITOR-BRIEF.md:71`), and it had no reason to expect
the ledger to need the same care, because sahjhan locks appends (sahjhan #21).

## F2 Quiz answers reach the ledger and the transcripts

#73's design keeps the bank in the vault, never the ledger, because the ledger
can be read with `cat`.

- `enforcement/hooks/post_tool_hook.py:92` records every Bash command
  verbatim as a `bash_command` event. The run's ledger holds 74 that name
  `quiz_stage.py`, and 71 of them carry `--answer <text>`.
- The generation subagent's transcript
  (`…/subagents/agent-ac6825c1e4388ac7f.jsonl`, 146 lines with `--answer`) and
  one persisted tool output (`…/tool-results/bz288ir3d.txt`, 70 lines) hold
  the same text. Both sit under `~/.claude/projects/`, where the orchestrator's
  Read tool can reach them. The sandbox refused the subagent's attempt to
  delete the tool output.

The orchestrator read none of them, and no quiz was posed in this run.

## F3 A second segmenter turns a read into a source write

`_sahjhan_bootstrap._shell_command_segments` (`:959`) splits only on operators
that shlex returns as tokens of their own, so `events.toml;` keeps its `;`.
Reproduced against the shipped module:

```
cd <plugin> && sed -n 255,280p enforcement/events.toml; grep -n -i "x" enforcement/hooks/*.py | head -10
_bash_write_targets -> ['enforcement/hooks/*.py']     # with "toml ;" spaced: []
```

The `grep` tokens join the `sed` segment, `_sed_inplace_targets` (`:1020`)
finds `-i`, and the TDD gate blocks a read: "BLOCKED: bash writes to source
file 'enforcement/hooks/*.py' but no failing test is recorded." W15 made
`_shell_norm.shell_segments` the sole segmentation owner.
`TestSegmentationHasOneOwner` (`tests/test_shell_segmentation.py:130-158`)
flags only `re.split(` lines that contain `&&`, so a segmenter built on shlex
tokens passes it.

## F4 The script guard misreads interpreter flags

`_script_path_from_command` (`_sahjhan_bootstrap.py:163-173`) treats every
option as a single token. Reproduced against the shipped module:

```
python -W ignore probes/p18.py          -> 'ignore'
python -X importtime -c "import tqdm"   -> 'importtime'   (returns before it reaches -c)
python3 -u x.py                         -> 'x.py'         (control)
```

Each produces "BLOCKED: Bash command invokes unreadable out-of-tree script
'ignore'". The subagents hit 25 of these blocks in total. Most came from a
script created and run in one command (`cat > p.py <<EOF … EOF` then
`python p.py`), which the guard cannot read because the file does not exist
yet; the message does not say to write the file first and run it in a second
call. One block names `/var/folders/8b/…/T//el.py` for a command written as
`$TMPDIR/el.py`: `_expand_script_path` expands `$TMPDIR` from the hook's
environment, not from the sandboxed shell's (`/tmp/claude-501/…`). Text inside
a quoted `sed` expression was also read as a script (`'probes/7a/'`).

## F5 The harness refuses the Justine summary file

Justine's `Write` of `docs/holtz/justine/SUMMARY.md` returned
`<tool_use_error>Subagents should return findings as text, not write report
files.` Three files tell her to write it: the dispatch prompt
(`references/phase-audit.md:15`), `references/justine-skill.md:54` and
`references/status-file-format.md:42`. She put the summary in her final report
instead.

## F6 The plugin root is empty in the agent shell

The run's first command was the skill's literal Step 0 command,
`python3 "$CLAUDE_PLUGIN_ROOT/skills/holtz/scripts/boundary_check.py"`. It
failed with `can't open file '/skills/holtz/scripts/boundary_check.py'`, and
`echo` printed `PLUGIN_ROOT=`. From then on the orchestrator put
`export CLAUDE_PLUGIN_ROOT=…` in front of its commands and wrote the path into
every subagent brief. Transition gates such as `audit_complete`'s
`snapshot_compare` expand `$CLAUDE_PLUGIN_ROOT` from the caller's environment;
this run did not reach one.

## F7 The Stop hook makes the orchestrator busy-wait

The Stop hook blocked three turns in recon with "Audit is in state 'recon'
which is not terminal." Background-agent notifications arrive only after a
turn ends, and the harness blocks a foreground `sleep`. So the orchestrator
polled with loops of `python3 -c "import time; time.sleep(5)"`, about 31
minutes in all between 22:17 and 22:57Z, and one loop hit the 600 s Bash cap.
The block's escape names `! sahjhan daemon stop`, while the arming banner names
`holtz-stop`.

## F8 Every Read and Write is recorded twice

Each Read lands two `file_read` events. One is stamped `agent:hook-eval`
(sahjhan's `hooks.toml` auto_record, `file_path` only). The other is stamped
`agent:cli` (`file_path`, `line_start`, `tool`). `source_edit` gets the same
pair. This run has 168 `file_read` and 348 `source_edit` events, exactly half
from each writer. The stamp `agent:hook-eval` is not the declared producer
`engine:auto_record:Read`, which is ho-8pgmnbn's question.

## F9 STATUS names the protocol as the project

`enforcement/templates/status.md.tera:4` renders
`**Project:** {{ protocol.name }} v{{ protocol.version }}`, which printed
"holtz v1.0.0" for a tqdm run. `:8` printed `Run: ?` although the active
ledger was `run-1`.

## What held

- The boundary: `BOUNDARY: confined` after `holtz-start`. The first attempt
  was the typo `holts-start`, which correctly did nothing.
- Fresh-clone detection: the orchestrator checked `git reflog`, saw that its
  saved notes described a different checkout, and started fresh instead of
  resuming.
- `recon_complete` refused to pass until `quiz_bank_generated` landed.
- At the first unsatisfiable gate the orchestrator stopped and named it, as
  SKILL.md's broken-enforcement HARD-GATE requires.

## Not verified

- F1's mechanism comes from reading the code and matching it to the ledger's
  timing; no reproduction has run.
- F5: what the harness keys its refusal on.
- F6: whether the harness offers a supported way to export a variable into
  the agent's shell.
- F7: whether a sandboxed `!` line can signal the daemon (`cmd_daemon_stop`
  sends SIGTERM by pid).
- F9: whether `template_instance_id` is missing from sahjhan's render context
  or simply unset by holtz.
