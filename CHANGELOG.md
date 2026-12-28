# Changelog

All notable changes to Holtz will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.172.1] - 2026-12-28

_Changes since v0.170.51_

### Added
- **patterns:** add the five bug patterns proposed in #90
- **skill:** render the handoff between windows, and ship the fixer's brief

### Fixed
- **enforcement:** leave recon only with a lint command and interpreter that run
- **enforcement:** lint with the command recon recorded, not one from the environment
- **skill:** name the audited project, and say what a test-only finding was shown against
- **enforcement:** refuse an id nobody filed as unknown, and give one context limit
- **enforcement:** read the program an interpreter takes on stdin
- **enforcement:** stop three hooks reporting a state that is not so
- **enforcement:** charge a quiet commit by its hash, and keep BLOCKED for blocks
- **enforcement:** read a variable set after an option, and a script behind a redirect
- **skill:** hand over from fixing to lens rotation when nothing left blocks a lens
- **skill:** finalize without waiting for someone to answer about new patterns
- **skill:** say one thing about re-filing a deferred finding and checking Justine's
- **enforcement:** keep Justine's reachability when the merge joins two findings
- **enforcement:** give a second hardening commit a way out of the commit gate
- **enforcement:** let the merge agent decide which findings are the same bug
- **enforcement:** run the test that reads a changed README, not the whole suite
- **skill:** drop the impact graph's risk score, which nothing ever set
- **skill:** add the links a lens sweep finds to the impact graph
- **enforcement:** do not run the whole suite because a README changed
- **enforcement:** let an affected suite run narrow
- **skill:** teach the sweep brief, and quiz every sweep that follows it
- **enforcement:** drop the lens quiz questions that can be guessed
- **enforcement:** let the lens quiz ask questions that cannot be guessed
- **enforcement:** keep the amplification breaker reading after pattern rounds stop
- **skill:** redesign a fix that caused two open findings instead of patching it
- **skill:** send a final sweep back only for what converge refuses
- **enforcement:** owe one stale sweep a run, just before the final sweep
- **enforcement:** count a lens iteration only for a clean sweep of its own
- **enforcement:** say why a green suite run was not recorded, and when one was
- **enforcement:** hold fix_commit to the finding's own blast radius and hardening
- **enforcement:** refuse a blocked command typed with the engine's platform name
- **skill:** put each fixer's worktree on the audited branch before it reads code
- **enforcement:** let a resume typed in a longer line turn enforcement back on
- **enforcement:** ask for the finding's own failing test when its fix is committed
- **enforcement:** stop PYTEST_ADDOPTS from hiding a failing test in a full green
- **skill:** leave recon before Step 6 records its first finding
- **enforcement:** judge a source write by where it lands, not by the session's cwd
- **enforcement:** judge a shell write by the agent that makes it
- **enforcement:** refuse a write to a ledger or rendered document however it is spelled
- **enforcement:** refuse to move or delete a run's ledger and rendered documents
- **enforcement:** let holtz-start arm after a daemon died mid-run
- **enforcement:** let a second audit start, and stop calling a finished one dead
- **skill:** archive a run without putting violations on the next one
- **enforcement:** pin sahjhan 0.29.2, which holds a run to its own config
- **skill:** drop prediction scoring and keep the Step 4 list
- **enforcement:** hold every sahjhan call to the audit's own config, wrapped or not
- **skill:** teach the route from one lens to the next; refuse a hand-written completion
- **enforcement:** pin sahjhan 0.29.1, whose set complete runs its gates
- **enforcement:** count each finding once in SUMMARY.md
- **enforcement:** write SUMMARY.md when the run converges
- **enforcement:** hash the working tree when the target gitignores docs/ or .claude/

### Documentation
- **readme:** say what sends a final sweep back to the fix loop
- postmortem of tqdm run 2 from its 28 sessions; file 28 defects and an ask

### Infrastructure
- arm the second daemon a second after the run it follows
- pass on CI's node 24.24.0 and on Linux's engine name
- **store:** hold the v0.172.1 release notes for the owner's review
- **store:** ask sahjhan to drain a gate command's output while it runs
- **store:** hand off recording the target's lint command, the last thing before a run
- **store:** hand off keeping Justine's reachability on a join, with the suite green on v0.171.9
- **store:** close the umbrella on what recorded evidence means
- **store:** hand off matching merge twins, with the suite green on v0.171.6
- **store:** hand off matching merge twins, and hold two questions
- **store:** hand off the lens quiz's blind check
- **store:** hand off making verify_suite's affected scope narrow
- **store:** ask sahjhan to refuse an event type the config does not declare
- seed a protocol state through a gateless transition, not a hand-written row
- **store:** adopt sahjhan 0.29.1 in three steps; ask for a config seal on run ledgers
- **store:** file the last six run 2 defects; put every open task under one root
- **store:** owner rulings on tqdm run 2 and seccomp; GitHub #73 is closed
- **store:** tqdm run 2 converged; file GitHub #90 and #91 and the transcript analysis
- **store:** record the owner's deferral of ho-83hj0mk until tqdm run 2 converges (2026-12-15 status sitting)
- **store:** record tqdm run 2 as failed; file its cause and the STATUS project bug
- **store:** close ho-5d2pmmk on eaef619; record the owner's rulings on run 2 and ho-skmgw1p
- **store:** file ho-c3wabwr and two children, what stopped tqdm run 2 in the fix loop
- **store:** close ho-0188cpz on the owner's word; a fresh tqdm clone confines
- **store:** ho-0188cpz's interactive TUI cases do not reproduce
- **store:** ho-0188cpz's plugin case does not reproduce; ho-fjtbqef reproduced
- **store:** file ho-9sszgx6 and four children, what stopped tqdm run 2 at Step 0
- **store:** close ho-ke67p9v on 686ee8a
- run the PR-only contract sync check in pre-release-check.sh
- **store:** v0.170.51 is released; close ho-e4ek1jq and ho-8xy0qsd; hand off tqdm run 2

## [0.170.51] - 2026-12-07

_Changes since v0.170.16_

### Notes

**sahjhan is pinned at 0.29.0** (was 0.28.2). From 0.28.3, one lock covers
a writer's first read of the seal through its last save, renders included,
and the integrity check waits for it, so parallel audit subagents can file
findings. From 0.29.0, an event field can name the declared set its values
come from (holtz uses it to refuse a lens outside `[sets.perspective]`), and
a render reached through the active-ledger marker names its run.

**A run started on v0.170.16 cannot continue on this release.** This release
changes `enforcement/trusted-callers.toml`, one of the files sahjhan seals
when a run starts. Such a run's ledger refuses with `integrity_error` naming
that file.

### Fixed
- **enforcement:** teach the script guard ruby 3.3's options that take an argument
- **post-commit:** edit the README badges in a way GNU sed accepts
- **enforcement:** name the audited project in STATUS.md and SUMMARY.md
- **enforcement:** refuse a lens outside the perspective set at the event call
- **enforcement:** pin sahjhan 0.29.0, which names the run a marker-resolved render belongs to
- **fix-loop:** teach when to record iteration_complete, which lens completion needs twice
- **enforcement:** make converge's comments say what its gate list checks
- **fix-loop:** redraw the convergence diagram to the lens and converge gates
- **convergence:** leave final_sweep with sweep_dirty before a not-converged iteration boundary
- **convergence:** run Step 16's resweep inside final_sweep, before converge
- **enforcement:** deny reads of a subagent's spilled Bash output once it stops
- **enforcement:** name holtz-stop in the mid-audit daemon-stop denial
- **enforcement:** holtz-start denies reads of the project's subagent transcripts
- **enforcement:** let a turn end while the orchestrator's background agents run
- **enforcement:** say when post_tool_hook drops a tool event's ledger write
- **contract:** name each writer in ENFORCEMENT-CONTRACT.md as the engine stamps it
- **enforcement:** record each Read, Write and search once, from post_tool_hook
- **audit:** Step 6-8 subagents record each finding themselves, from their own ID block
- **enforcement:** say whether a failed engine call timed out or could not start
- **coverage:** fail the 80% gate where its summary line says it failed
- **enforcement:** pass a NotebookEdit's path to PostToolUse hook eval
- **enforcement:** resolve a ruby script against its -C or -X directory in the script guard
- **enforcement:** teach the script guard ruby's and node's options that take an argument, measured against each interpreter
- **enforcement:** read a >| target in the protected-path redirect check
- **justine:** write her summary as JUSTINE-SUMMARY.md, a name the harness lets a subagent write
- **enforcement:** step the write scan's tee and sed -i targets over redirections
- **enforcement:** close the bash write scan's blind spots for wrappers, same-line variables, &> and a glued >
- **enforcement:** read a Bash line as bash does in _shell_norm, and retire the TDD scan's quote carry
- **enforcement:** export CLAUDE_PLUGIN_ROOT into the agent's shell from SessionStart
- **enforcement:** pin sahjhan 0.28.3, which serializes render, seal and verify
- **post-commit:** leave the coverage badge alone when .coverage predates the source
- **enforcement:** teach the script guard the python and bash options that take an argument
- **enforcement:** stop the write scan's quote carry crossing a line or an escaped operator
- **enforcement:** route the bootstrap's write-target scan through shell_segments
- **enforcement:** keep quiz_stage arguments out of the bash_command ledger events

### Documentation
- changelog for v0.170.49
- **readme:** a new lens goes in the registry and in [sets.perspective]
- **readme:** say the MEDIUM cap limits deferrals and that the stale sweep can stand in after eight rounds
- **readme:** describe convergence as the converge gate defines it
- postmortem of the tqdm run-1 audit on v0.170.16

### Infrastructure
- **store:** attach the approved v0.170.49 release notes; close ho-rd1k5xm and ho-z4x8jgy; start the release
- **store:** file ho-e4ek1jq, the release; record the owner's approval of the notes and answer on tqdm run 2
- **store:** ho-rd1k5xm's release-notes draft is untracked again, on the owner's choice
- **store:** ho-rd1k5xm's handoff: the release-notes draft is reviewed as a git diff
- **store:** hold ho-rd1k5xm on the owner's review of the redrafted release notes
- **store:** close ho-3x0j4pv on b188ded and ho-183m4q8 on 4cec72e; refresh ho-nkq5p22's handoff
- **store:** close ho-k22fh14 on 709a242; close ask ho-j0j2a5k, answered by sahjhan v0.29.0; file ho-3x0j4pv
- **store:** close ask ho-whmfx2g, answered by sahjhan v0.29.0; file ho-k22fh14, the pin
- **store:** hold ho-83hj0mk and ho-nkq5p22 on owner questions; rank the sahjhan asks first
- **store:** close ho-vdpxp8r, the move to meshwork v0.6.0
- move the meshwork pin to v0.6.0
- **store:** file ho-rd1k5xm, the release-notes draft, held on asks ho-whmfx2g and ho-j0j2a5k
- **store:** close ho-pzd5q77 on a9c0913 and the ho-0mp00zf tree
- **store:** close ho-8ycw2ke on 180b108
- **store:** close ho-hf99yex on 945839b
- **store:** close ho-384pnec on 432e689; make it ho-0mp00zf's fifth child on the owner's word
- **store:** close ho-341g7s6 on 8e845fb; file ho-384pnec (Step 15 item 7 runs iteration_boundary from final_sweep)
- **store:** make the four convergence defects next session's priority, under ho-0mp00zf
- **store:** close ho-xegeyr9 on the owner's word
- **store:** record ho-xegeyr9's README commit; block it on the owner's confirmation line
- **store:** record ho-xegeyr9's second README pass, still uncommitted for the owner
- **store:** block ho-xegeyr9 on the owner's review of an uncommitted README draft; file four defects it turned up
- **store:** close ho-ymzptjh on d7764d2 and 2474baf; hand off ho-nkq5p22 with this session's fixes
- **store:** close ho-rf7a7cg on c0d5207; record the owner's 2026-11-18 rulings on ho-ymzptjh and the release
- **store:** block ho-ymzptjh on the owner after d7764d2 built its transcript half
- **store:** close ho-9yqaepa on 2e51163; file ho-rf7a7cg, the daemon-stop denial still names the unverified `!` escape
- **store:** close ho-j9e2ngx
- **store:** close ho-x879ygg
- **store:** close ho-kzytx3y on a667efc; file ho-j9e2ngx, a tool event's write dropped silently on a timeout
- **store:** close ho-53afgpb on 3860286
- **store:** close ho-hgdy3td on e916315
- **store:** close ho-t7ez9z9 on 2d4c23f
- **store:** close ho-r1f4swz on 8d982e5
- **store:** decide twelve of the open rulings on the owner's delegation; file the nine builds they make
- **store:** hand off ho-nkq5p22, tqdm run 2, with what changed since run 1
- **store:** close ho-4yjyr8b on 9fbeb24
- **store:** close ho-5pztkdr on 716ab99; file ho-4yjyr8b, ruby -C/-X move the script's directory
- **store:** ho-v4915gd ruled keep-permanent and closed; ho-5pztkdr's table is measured, not read from --help
- **store:** close ho-js2bhr9 on f042e12
- **store:** close ho-w0gs9mn on c833bf1; start ho-5pztkdr
- **store:** the 11-17 rulings — ho-w0gs9mn renames Justine's file, ho-5pztkdr's table gets a --help drift test, ho-e7twdah ruled and closed; file ho-js2bhr9
- **store:** close ho-b93fham on 62f2169
- **store:** close ho-fbdan5g on b34f6ba; file and start ho-b93fham, tee and sed -i targets across redirections
- **store:** close ho-wn1ejgh and ho-1cgn9je on a72776f; note its effect on ho-e7twdah and ho-fbdan5g
- **store:** file ho-wn1ejgh, the bash-exact segmenter ho-hk7fpaw ruled; ho-1cgn9je needs it
- **store:** the 11-02 sitting — ho-hk7fpaw ruled quote-aware and closed; ho-nkq5p22 no longer needs ho-83hj0mk
- **store:** hand off ho-w0gs9mn, waiting on the owner's choice of route
- **store:** two more stand-in occurrences on ho-dp4pn6q
- **post-commit:** keep the suite's coverage settings out of the badge fixture's subprocesses
- **store:** file ask ho-whmfx2g to sahjhan; hold ho-183m4q8 on it
- **store:** close ho-2tnnskn
- **store:** close ho-5hax9en
- **fixtures:** reap the test daemon while `daemon stop` waits, not after its 5 s poll
- **store:** close ho-f859ass; file ho-5hax9en; put the harness's report-file trigger on ho-w0gs9mn
- **store:** close ho-a2xxt4a and ho-0mvwg8q; carry sahjhan's residual to ho-v4915gd
- **store:** relate ho-a2xxt4a to ho-jb2pkyj, the coverage rounding ruling
- **store:** hand off ho-a2xxt4a, started and next in the queue
- **store:** close ho-ra3qe4q; file ho-1cgn9je and ho-5pztkdr
- **store:** close ho-2pkvaf3, correct ho-z85jdyn's record
- **store:** close ho-z85jdyn; file ho-fbdan5g and ho-a2xxt4a
- **store:** close ho-8d7yrc6, quiz_stage arguments are off the ledger
- **store:** drop an edgeless id from ho-8d7yrc6's handoff
- **store:** hand off ho-8d7yrc6, next in the queue
- **store:** file ho-z4x8jgy, what killed the tqdm run-1 audit
- **store:** v0.170.16 is released; close ho-t6y4jz0

## [0.170.16] - 2026-10-20

_Changes since v0.170.15_

### Notes

**sahjhan is pinned at 0.28.2** (was 0.28.0). From 0.28.1, `hook eval`
answers a config or ledger that fails to load with `ok: false` —
`config_error` (exit 3) or `integrity_error` (exit 2) — instead of an allow,
and both tool hooks read that as a failure: during a live audit,
`pre_tool_hook` refuses the edit and `post_tool_hook` warns, each quoting the
engine's message.

**A run started on v0.170.15 cannot continue on this release.** This release
changes `enforcement/trusted-callers.toml`, one of the eight files sahjhan
seals at `init`. Such a run's ledger now refuses with `integrity_error`
naming that file; while the run is live, Write, Edit and NotebookEdit are
refused and every other tool call carries the warning.

### Fixed
- **enforcement:** a config or ledger that fails to load is not an allow

### Documentation
- v0.170.15 is released; the handoff names what is still open

### Infrastructure
- **store:** close ho-rd651pw, file the release as ho-t6y4jz0
- adopt meshwork as the worklist

## [0.170.15] - 2026-10-20

_Changes since v0.141.3_

### Notes

**`$HOLTZ_PYTEST` is no longer read.** The suite is always
`<python> -m pytest -x --ff --tb=short -q`, and only the interpreter varies:
an in-tree virtualenv (`.venv/` or `venv/` holding `pyvenv.cfg` — uv,
virtualenv, in-project poetry) is found without any setting; otherwise
`$HOLTZ_PYTHON` names an interpreter outside the tree (conda, poetry's cache);
otherwise `python3`. A run with `$HOLTZ_PYTEST` set prints a line saying it is
ignored. A project whose suite ran under a wrapper (tox, out-of-tree poetry)
sets `$HOLTZ_PYTHON` to that environment's interpreter instead. `$HOLTZ_LINT`
is unchanged. The `suite_green` courier now records only for the plugin's own,
hash-pinned `verify_suite.py`, a compiled interpreter, and a run that passed
at least one test.

**The primer's 5 s status timeout is unchanged.** The primer's three failure
paths now emit a degraded notice instead of exiting silently, and
daemon-death detection runs ahead of the `sahjhan status` subprocess. **That
subprocess's 5 s timeout predates this release and is not touched:** a
`status` call that exceeds it is the same event it always was, and any
occurrence after this release is not a regression from it. Such a run now
says so, and names which exception fired (`TimeoutExpired` vs `OSError`).

The intermittent primer-test failures are **explained, not fixed.** An
occurrence was caught 2026-09-23 with the notice naming `TimeoutExpired`: a
`/bin/sh` mock that does no work, overrunning the 5 s cap in a serial test run
on a loaded machine. The same tests pass standalone. It is load, not a wedged
daemon or a wrong binary path.

### Added
- **enforcement:** H11 — a gate's escape word must name a writer it may trust
- **fix-loop:** the loop serializes commits, not findings
- **enforcement:** a linked worktree reaches its project's daemon
- **enforcement:** the fix loop works what a user can reach
- **enforcement:** one hardening commit takes a module off the board
- **enforcement:** a theoretical finding takes itself off the board
- **merge:** execute the merge protocol instead of reasoning through it
- **enforcement:** scope the fix-loop TDD gate to the agent doing the editing
- **enforcement:** redefine convergence as D4's four conjuncts under D5
- **enforcement:** require a reachability grade on every finding
- **enforcement:** let a stale sweep discharge the owed round past round 8
- **enforcement:** cap a pattern round at 3 new items and make it close as many
- **enforcement:** stop owing a round while 25+ pattern-filed findings are open
- **enforcement:** block the next dispatch when amplification diverges
- **enforcement:** measure amplification per pattern round
- **enforcement:** the batch deferral escape and DEFERRED.md
- **skills:** cap the pattern brief and every artifact by bytes
- **enforcement:** refuse to start the fix loop with a second worklist on disk
- **enforcement:** render the punchlist as one capped line per open finding
- **enforcement:** batch deferral, and a boundary that requires it
- **skills:** route the fast path off Opus, read the brief compact, run the tail suite once
- **enforcement:** stop owing a pattern round after two dry ones
- **skills:** add the stale sweep as a named step in the fix loop
- **enforcement:** split the punchlist into open work and an archive
- **enforcement:** merge into the ledger, and query the worklist
- **enforcement:** arm the sandbox fuse
- **enforcement:** record suite_green through a courier hook
- **enforcement:** holtz-start and holtz-stop raise the audit boundary
- **deps:** pin sahjhan 0.21.0

### Fixed
- **enforcement:** a suite_green rests on the pinned script, a fixed pytest command, a compiled interpreter and a real count
- **fix-loop:** write the rework path, and stage explicitly
- **enforcement:** narrow the round-cap claim and record the hardening-batch scope
- **migrate:** audit claims are read by their header, and every migrated event validates
- **resolve:** a marked binary is hashed before it is trusted, and re-hashed only when it moves
- **migrate:** migrated events carry schema values, and --build-project re-runs add nothing
- **enforcement:** every gate names an escape — H12, and the 49 intents it found
- **enforcement:** the lower tail — a failed read writes nothing, and no escape names the wrong command
- **enforcement:** both tool hooks read hook eval one way, and neither degrades in silence
- **enforcement:** gate converge on the deferral record, not on a file that always exists
- **skills:** bring the fix-loop and convergence docs to the shipped protocol
- **enforcement:** merge_finding requires an open target of at least equal severity
- **enforcement:** release an abandoned audit, and stop reading --in-place as read-only
- **enforcement:** register NotebookEdit consistently and trust the bootstrap caller
- **enforcement:** the theoretical courier fires on execution, not on mention
- **enforcement:** only the courier's theoretical deferral closes a CRITICAL
- **deps:** pin sahjhan 0.28.0, which answers the ask item 18 stopped on
- **enforcement:** the theoretical exclusion must agree with the board's own grade
- **enforcement:** one segmentation owner, splitting on & and on the resolved command
- **enforcement:** the loop rewrites the hash the discharge is keyed to
- **tests:** W14 broke 15 tests the fast subset does not run
- **enforcement:** put the amplification breaker on the path the docs teach
- **enforcement:** check daemon death before status, and say so when degraded
- **enforcement:** write the actor's own bucket, not the whole map
- **deps:** pin sahjhan 0.27.0, which is where enforcement_merge lives
- **enforcement:** each script's parser refuses exactly what its courier refuses
- **enforcement:** scope the sweep window to the sweep
- **merge:** read the whole row, and require the grading that decides routing
- **enforcement:** scope lens completion to the lens
- **merge:** require a stated lens and carry it through the merge
- **tests:** the hook runner keeps the hook's stderr and exit code
- **skills:** construct the probe socket inside the try
- **enforcement:** fix_commit asks about the tree its caller is standing in
- **deps:** pin sahjhan 0.25.0, so a worktree beside the checkout finds the ledger
- **enforcement:** a refused transition discharges nothing, and the ledger says which one
- **enforcement:** converge no longer requires the MEDIUM budget be spent
- **enforcement:** express the TDD window declaratively, on the engine's own anchor
- **enforcement:** pair TDD evidence by row and scope its window to the actor
- **fix-loop:** teach the field set the engine actually requires
- **enforcement:** resolve the audit-active probe at the project anchor
- **fix-loop:** say three in flight where three are dispatched
- **enforcement:** a sibling's pending commit is not this actor's charge
- **lint:** H8 must not warn on an escape that carries no gates
- **enforcement:** run every taught command against the engine, not just the hook
- **skills:** decide cold-file coverage from the ledger, not from a render
- **enforcement:** stamp the pattern round with the phase and step it ran in
- **skills:** sweep every open finding, not just the ones the run touched
- **skills:** number the compact brief read in every subagent brief
- **skills:** route fix subagents by the criteria P1.2 measured
- **skills:** give the compact brief read its own numbered step
- **enforcement:** charge the stall counter to the actor that ran the command
- **enforcement:** discharge the pattern obligation on the transition that satisfies it
- **enforcement:** revert P0.1's boundary gate and triage default
- **skills:** scope the resweep, and stop reading the punchlist with the prose parser
- **enforcement:** a finding's severity is its latest filing
- **skills:** restore the full pattern_done invocation, and fail on H6
- **enforcement:** derive the pattern round's yield from the brief
- **enforcement:** owe the pattern round at the boundary, not at the commit
- **skills:** cut rationale out of the instruction files
- **skills:** stop mandating writes the enforcement chain denies
- **enforcement:** count each finding once, wherever findings are counted
- **enforcement:** render a punchlist that parses, one row per finding
- **enforcement:** decide the pattern block on the ledger, not on a snapshot
- **enforcement:** indirection is not a second door into a blocked command
- **enforcement:** reading the tree does not stall the protocol
- **enforcement:** expand variables in script paths before resolving them
- **enforcement:** holtz's own boundary file is not a source change
- **enforcement:** never lower the boundary because the binary is missing
- **enforcement:** fail closed when the daemon reports the boundary is gone
- **enforcement:** anchor manifest paths at the project root (#85)

### Documentation
- remove the refuted security claim; draft the release changelog
- W13 and W32 close by ruling, and item 33's design is ruled — 29 of 32 units, 47 of 51 items
- W27 is done — 25 of 32 units, 42 of 51 items
- W27's V9 download half ran — the vendored pin reproduces byte for byte
- item 39's config-fault half is filed as sahjhan#51
- W25 is done — 24 of 32 units, 39 of 51 items
- P4 has started — 23 of 32 units, 36 of 51 items
- the board is 21 of 32 units, and two of the handoff's traps were wrong
- W31 closed item 50; P2 is finished and the board is P3
- W14 is done, and the thing item 10 does not do
- item 17 ruled open, and the first full suite to cover this branch
- W13 closed item 37; item 17 is open, and the control says why
- W11 is done, and the three things it does not close
- sahjhan#49 shipped in 0.27.0, and W11 is queued to start on it
- the full suite's result, and a third reading of two traps
- W11 is stopped upstream, and W10 is done
- the flake's reason, captured — and what it rules out
- W06 done, and the two things it does not close
- count the dashboard instead of carrying the number forward
- one handoff, kept in place, that says what to do next
- release means all 49 items, and the gate that said otherwise was ours
- say in the handoff that the caller-anchor migration is owed, not absent
- track the plan and spec record left untracked by earlier sessions
- record the 0.25.0 integration and what item 43 is now waiting on
- the P0.3 row said OWED after it shipped
- P0.3 is shipped, and the queue is empty
- D40 shipped, and what the commit gate forecloses for D39
- record what a linked worktree measures for P0.3
- cite the eligibility gate's post-amend hash
- cite the theoretical courier's post-amend hash
- cite P4.1's post-amend hash
- record P0.3's engine half and the courier it still owes
- record P0.5's reachability field and D4's convergence package
- record D8's sweep swap against the status file
- record D7's round cap and merge primitive against the status file
- cite hashes that are actually on dev in the status file
- record D6's backpressure conjunct against the status file
- record P0.1's breaker as shipped against the status file
- record D2's escape, measurement, and blocked gate against the status file
- record the engine half of D2's escape against the status file
- record P2.1 and P3.5's artifact cap against the status file
- record D20's ledger-derived cold-file scan against the status file
- record D22's restored phase/step against the status file
- record D21's widened sweep population against the status file
- record the unburying against the status file
- record the six shipped queue items against the status file
- record Jon's 27 rulings against the status file
- restore the convergence spec to the 08-18 original; status moves to its own file
- P0.1 is PARTIAL — its convergence half is owed, not rejected
- mark P0.1 and P0.2 done on the punchlist
- mark P1.2, P1.6 and P2.2 done on the punchlist
- mark P0.2 partial, with the two rejections and their reasons
- mark P0.4 done and record what the archive is actually for
- mark P0.4, P4.2 and the P3.6 sequel on the punchlist
- record the tqdm process post-mortem and its proposal punchlist
- record the boundary hooks in the architecture inventory
- close out the sandbox-boundary plan
- plan the holtz half of the sandbox boundary
- close out the suite-cost plan at v0.141.3

### Infrastructure
- **migrate:** judge the archive migration per directory, not by a local event count
- **coverage:** report the repo's own directories, not the temp copies tests execute
- declare the test dependencies as a PEP 735 group; pause W27 with every decision ruled
- cross-check the sahjhan pin, and give --all a ledger per run
- direct unit coverage for the delta's new enforcement predicates
- a venv shim with one prefix, instead of sourcing per command
- fixtures for worktree cwd, two actors, and taught-command fields

## [0.141.3] - 2026-07-27

_Changes since v0.138.3_

### Added
- **enforcement:** prove the suite green once, keyed to the working tree
- **enforcement:** generate the enforcement contract from the config (#82)
- **enforcement:** statically analyze the enforcement layering (#82)

### Fixed
- **enforcement:** prove the suite once, on content rather than on HEAD
- **enforcement:** three checks for the gate defects still in the tree (#82)
- **enforcement:** close the bang-prefix bypass of sahjhan command blocks

### Changed
- **enforcement:** read the suite result instead of running it again
- **enforcement:** run only the tests that cover what changed
- **enforcement:** fail fast in the pytest gates without truncating the suite

### Documentation
- document the suite-evidence mechanism and record T6
- record T4/T4a and the commit-invariant-hash question
- record T1 and the T2 design for the suite-cost work
- record Phase 4 and the ratchet's first round (#82)
- plan for static analysis of the enforcement layering (#82)

## [0.138.3] - 2026-07-25

_Changes since v0.138.2_

### Fixed
- **enforcement:** record context_reset from a real reset, not any prompt (#79)

### Infrastructure
- cover the SessionStart hook in the release smoke test

## [0.138.2] - 2026-07-22

_Changes since v0.138.1_

### Fixed
- **enforcement:** derive pattern-overdue counter from the ledger (#77)

## [0.138.1] - 2026-07-21

_Changes since v0.138.0_

### Fixed
- **enforcement:** read Bash stdout from tool_response.stdout (#75)

## [0.138.0] - 2026-07-17

_Changes since v0.137.2_

### Added
- **enforcement:** generate lens quiz bank from the graph during recon, vault-only (#73)

### Fixed
- **enforcement:** fix_commit auto-emits finding_resolved (sahjhan 0.18.0 emits)

### Infrastructure
- **enforcement:** cover quiz_stage.py validation + marker output (#73)

## [0.137.2] - 2026-07-15

_Changes since v0.136.0_

### Added
- **enforcement:** add reversible awaiting_human pause state (#69)

### Fixed
- **enforcement:** count only source edits for the fix-loop "N events" nudges (#70 item 7)
- **enforcement:** re-pin sahjhan 0.15.0 → 0.17.0 (ship #63 stderr + gate fixes)
- **enforcement:** apply the TDD gate to bash source writes (#71)
- **enforcement:** allow wrapped sahjhan re-sync through stall block (#70 item 1)
- **enforcement:** scope TDD pre-edit gate to in-repo source (#70 item 2)
- **enforcement:** make test/lint gate commands overridable; fix fix-loop doc drift
- **enforcement:** scope fix_commit breaker per-iteration; bootstrap pattern_check from zero
- **enforcement:** subagents run TDD in-tree; docs match agent-agnostic hooks

### Infrastructure
- **enforcement:** cover fail-closed branches of the bash TDD gate (#71)

## [0.136.0] - 2026-07-14

_Changes since v0.135.0_

### Added
- **enforcement:** clear before fixes, ~300K budget, subagent-dispatched fixes

### Fixed
- **enforcement:** record restricted events via daemon record_event op
- invoke Python via python3, not bare python, across skills/scripts/tests
- **enforcement:** pin sahjhan v0.14.2 (seal trusted-callers.toml)
- **build:** retire commit-msg hook; post-commit is the sole version bumper
- **enforcement:** pin sahjhan v0.14.1 (gate failure diagnostics) (#59)
- **skill:** main-agent fix-loop autonomy + first-run onboarding (#61, #59)
- **enforcement:** run gate scripts under python3, 3.9-safe (#59)
- **enforcement:** un-manage merge artifacts so merge_complete is reachable (#60)
- **build:** make the sahjhan pin a single source of truth (#59 footgun)

### Documentation
- changelog for v0.135.10
- changelog for v0.135.7

### Infrastructure
- make [skip-contract] escape reachable on pull_request [skip-contract]

## [0.135.10] - 2026-07-13

_Changes since v0.135.7_

### Fixed
- invoke Python via python3, not bare python, across skills/scripts/tests
- **enforcement:** pin sahjhan v0.14.2 (seal trusted-callers.toml)
- **build:** retire commit-msg hook; post-commit is the sole version bumper

### Infrastructure
- make [skip-contract] escape reachable on pull_request [skip-contract]

## [0.135.7] - 2026-07-13

_Changes since v0.135.0_

### Fixed
- **enforcement:** pin sahjhan v0.14.1 (gate failure diagnostics) (#59)
- **skill:** main-agent fix-loop autonomy + first-run onboarding (#61, #59)
- **enforcement:** run gate scripts under python3, 3.9-safe (#59)
- **enforcement:** un-manage merge artifacts so merge_complete is reachable (#60)
- **build:** make the sahjhan pin a single source of truth (#59 footgun)

## [0.135.0] - 2026-07-12

_Changes since v0.132.64_

### Added
- **enforcement:** pin sahjhan v0.14.0 and refresh status with --no-gates (#57)
- **enforcement:** surface daemon-vs-file state mismatch in stop block message (#57)
- **enforcement:** graduated daemon-stop policy — make the escape hatch reachable (#57)

### Fixed
- **enforcement:** record real file paths in protocol_violation events (#57)
- **enforcement:** remove living-doc renders that booby-trapped agent writes (#57)

## [0.132.64] - 2026-04-19

37 commits since v0.132.26. This is a hardening release: graduated daemon-lifecycle blocking, several enforcement-hook bypass patches, first-run correctness on fresh installs, and a full overhaul of the local dev loop so CI-breaking regressions fail in pre-commit and pre-push instead of in GitHub Actions.

### Issue #55 — Graduated daemon-lifecycle blocking

The previous behavior blocked every tool the moment the daemon stopped responding, which broke recovery — the agent needed to read files and run `sahjhan daemon start` to recover, but those very actions were blocked. The new model lets read-only tools (Read, Grep, Glob, sahjhan status/gate/lockhaven-*) pass through while Write/Edit/Bash-with-writes stay blocked, so the agent can diagnose and restart without tripping guards on the recovery path.

- Read-only tools and daemon recovery commands pass through even during a dead-daemon window (#55)
- Every skill-vended and runbook-vended `sahjhan ...` invocation now includes `--config-dir ${CLAUDE_PLUGIN_ROOT}/enforcement` so Claude doesn't have to guess it
- Daemon stderr is captured and surfaced on failure so the agent sees the actual error, not a generic "daemon unreachable"
- Termination messages now suggest recovery actions that actually work (previously pointed at a nonexistent `/stop` command and other dead ends)
- `--config-dir` detector broadened to catch inline "Run `sahjhan X`" prose, not just code blocks tagged `Run:`
- `enforcement/hooks.toml` sealed templates regenerated to emit the `--config-dir`-qualified commands

### Issue #33 — Terminated-audit recovery

When an audit terminates (daemon dies, sealed state goes corrupt), the primer tells the user to `rm docs/holtz/.sahjhan/` and start over. The MANAGED_DATA guard blocked that very command, trapping the user in a dead-end. Now when a terminated marker is present, the MANAGED guards lift so recovery proceeds, while the PROTECTED guards (enforcement/, bin/sahjhan) stay on — recovery doesn't mean free rein.

- MANAGED guards lift when the audit is terminated
- Parent-dir `rm` that would destroy managed state by proxy (`rm -rf docs/holtz`) stays blocked — the lift is narrow
- The SKILL-prescribed `cp daemon.pid daemon-init-pid` setup step is exempted explicitly (first-run users hit this on Bash #1)
- E2E tests walk both the block-during-active-audit and the allow-after-termination paths

### First-run correctness

A cluster of bugs that bit fresh installs on a downstream consumer's machine, none of which surfaced in dev because the dev environment already had the relevant state primed.

- Daemon-auth first-run bug: trusted-callers manifest was loaded at daemon start, so the first authed event after install-hooks.sh would reject because the in-memory map was empty
- Status-cache key mismatch: the cache indexed by protocol name but some callers queried by protocol version, causing silent miss-then-fallback-to-allow on the first audit
- Binary bootstrap skipped on non-audit projects (installing the plugin in a non-audit repo would try to rehash trusted-callers against paths that didn't exist)
- `bin/sahjhan` symlink creation moved to install-hooks.sh so `sahjhan ...` (bare) resolves on first boot, not after the first `ln -s`
- Hooks now invoked as `python3` instead of `python` — macOS's default `python` is often the Xcode 2.7 stub
- `smoke-test-hooks.sh` had been passing an invalid `--no-input` flag that masked real failures with a usage-error exit code

### Enforcement-hook hardening

Three bypass vectors closed and one false-positive removed, all under `_sahjhan_bootstrap.py`.

- **Interpreter-execute FP (closed):** the check that blocks `python -c "open(...).write(...)"` was firing on *any* interpreter command with a `-` flag and a protected-path substring. Legitimate calls like `python3 enforcement/hooks/primer.py` and `python -m pytest --cov=enforcement/hooks` were being blocked. Narrowed to the inline-code flags (`-c`, `-e`, `--eval`) that are the only invocations whose executable content is visible on the command line.
- **Wrapper-script FN (closed):** `bash /tmp/wrapper.sh` where the script itself writes to `enforcement/` slipped through — the command string had no protected-path reference. New `_out_of_tree_script_block` reads out-of-tree scripts, scans contents for protected-path references, and blocks if found (or if the script is unreadable — fails closed).
- **Protected-path arch dependence (closed):** the check used `realpath` on `bin/sahjhan`, following the symlink to the arch-specific binary. That made the block arch-dependent: macOS caught aarch64 but missed x86_64; Linux the reverse. Now a literal-prefix + boundary-char match (`os.sep` / `-` / `.`) catches every `bin/sahjhan-<arch>` regardless of which binary the symlink points at.
- **PROTECTED path guard scope:** restricted to cwds inside the plugin root so downstream projects with their own `enforcement/` or `hooks/` directories don't get false blocks from the plugin's PROTECTED prefixes.
- **Daemon-recovery exemption:** the exemption matched `sahjhan daemon start` anywhere in a chained command, letting `sahjhan daemon stop && sahjhan daemon start` slip past the block on `daemon stop`. Exemption is now segment-scoped.
- **Bash_guard bypass (closed):** backslash-escaped (`\cp`) and quoted (`"cp"`, `'cp'`) command-name forms now normalize before detection.
- **Nohup/env-wrapped sahjhan (fixed):** `nohup sahjhan ... daemon start` and `env FOO=bar sahjhan ...` were not recognized as sahjhan commands, so protocol_tracker, commit_gate, and bash_guard all missed their early-exit for daemon-start. Skipping leading wrappers and env-var assignments fixes it.

### TDD gate correctness

- `pre_tool_hook` treated sahjhan's block-exit (exit 1) as "daemon error" and collapsed the TDD-violation reason into a generic "ENFORCEMENT DEGRADED" message — the model couldn't tell it needed to record `test_failed_before_fix` first. Now the JSON payload from `hook eval` is parsed regardless of exit code.
- Absolute paths from Claude Code were forwarded verbatim to `hook eval`, so hooks.toml's `path_not_matches = "tests/**"` never matched. Paths are now normalized to cwd-relative before forwarding, restoring the tests/** exemption.
- New real-daemon E2E coverage walks through recon → fix_loop states, asserts the TDD gate blocks source edits with the canonical message, allows them after `test_failed_before_fix` is recorded, and exempts tests/** writes.

### Local dev loop ≡ CI gate

CI kept catching regressions (mypy, stale manifests, arch-dependent paths) that should have failed locally. The fix is mechanical, not procedural.

- **pre-commit** runs ruff + mypy + fast pytest subset + contract gate, and auto-regenerates `enforcement/trusted-callers.toml` (plus re-stages it) when staged changes touch tracked callers. No more "oh I forgot to rerun `hash-trusted-callers.sh`".
- **pre-push** runs the same fast subset on every push (ruff + mypy + fast pytest + contract gate, ~30s). CI runs the full test suite on dev pushes, so duplicating it locally is wasted time; the release-gate check (`scripts/pre-release-check.sh`) is run manually before cutting the release PR, not in the push path.
- `scripts/install-hooks.sh` **defaults to dev mode** — it installs git hooks and the sahjhan binary but does NOT wire enforcement hooks into `.claude/settings.local.json`. Running the plugin's hooks against its own dev session was the source of circular blocks that kept pushing work toward command-laundering hacks. `--simulate-downstream` opts in for explicit downstream verification; `--no-simulate-downstream` reverts.
- Exit helpers (`exit_ok`, `exit_warn`, `exit_block`, `exit_stop_*`) typed `NoReturn` so mypy narrows past exit guards — previously the `importlib` re-export in `enforcement/hooks/_common.py` erased the annotations, which led to a pattern of spurious `Item "None" of "Any | None" has no attribute` errors.
- `CLAUDE.md` now documents the dev-vs-simulate-downstream distinction and includes a "Before claiming anything works" section banning future-tense verification language ("should work", "in-flight", "good to go") without observed evidence.

### Trusted-callers manifest

- Every daemon-talking hook is now in the manifest (previously only the original five were, so new hooks silently had authed events rejected).
- Stale-hash fixes for hooks that were edited without manifest regeneration — the new pre-commit automation prevents this recurring.

### Test coverage

1618 → 1619 tests, 90.66% line coverage. New coverage:

- Terminated-audit recovery (E2E + managed-docs Write/Edit paths)
- Real-daemon audit flow (recon → fix_loop → terminal state transitions)
- Interpreter-execute FP (5 cases: script execution, `-m pytest --cov=`, `-u script`)
- Wrapper-script FN (5 cases: bash/python wrappers, in-tree trust, unreadable script fail-closed)
- Protected-path arch independence (every sibling arch binary)
- Stop gate, primer idle vs. active, managed-doc writes as individual E2E assertions

### CI

- mypy scope extended to `scripts/` and `enforcement/scripts/` (previously only the hook dirs were checked)
- Test isolation: `_common` module pollution no longer breaks the `hook_e2e` marker
- Coverage badge restored to actual value after subset-run side effects drifted it

### Pre-release checks

All passing:
- ruff: PASS
- mypy: PASS (44 source files)
- contract gate: PASS (39 commands)
- schema freshness: PASS
- full test suite: PASS (1619 tests, 90.66% coverage)
- hook smoke test: PASS (9/9 hooks)
- version: 0.132.64

## [0.132.24] - 2026-04-14

_Changes since v0.131.5_

### Added
- **testing:** add contract gate, expand shell idiom fuzzing, fix --version bypass

### Fixed
- add bash/sh to per-segment interpreter check in write guard
- enforce MANAGED_DOCS protection for Write/Edit tools
- block shell expansion bypass in bootstrap write guard
- prevent network download in binary-unavailable tests
- release workflow process substitution and missing network marker
- post-commit badge uses venv python for test count extraction
- post-commit test badge extraction broken by -q flag
- quoted path bypass in bootstrap guard and post-commit badge skipping
- post-commit badge update handles alt text and URL encoding
- post-commit hook uses venv python for coverage report
- stale ARCHITECTURE.md, trusted-caller hashes, and badge automation
- document missing convergence/finalize transitions and events
- add missing states to ARCHITECTURE.md phase table
- update stale counts in ARCHITECTURE.md
- restore DCO check claim removed in error
- restore marketplace install instructions
- update coverage badge to 90% (measured 89.75%)
- correct fabricated claims, stale counts, and missing entries
- narrow read_cache exception handling and update test badge to 1500
- add 4 missing states to ARCHITECTURE.md state machine diagram
- add hypothesis to CI deps and normalize sleep detection regex
- correct stale counts and commands in README, ARCHITECTURE, CONTRIBUTING
- enable subprocess coverage collection and fix smoke test bash compat
- lint fixes and update test badge count to 1488
- **ci:** correct coverage gate to 70% and fix lint
- resolve bootstrap hook blocking --help, redirect parsing, missing init (#53)

### Changed
- consolidate 7 _run_hook implementations into tests/hook_runner.py

### Documentation
- add testing methodology and contract gate to CLAUDE.md

### Infrastructure
- gitignore .hypothesis/ directory
- add E2E tests for quoted path bypass in bootstrap guard
- add sweep evidence tests for flat format, env var discovery, and edge cases
- add subprocess CLI tests for check_repro_evidence and check_severity_change
- raise coverage gate from 70% to 80%
- add pre-release gate script and simplify release checklist
- add hook chain integration tests for multi-hook sequences
- add deny message quality tests for all blocking hooks
- add property-based tests for parsers and enforcement invariants
- add failure mode tests for hook degradation scenarios
- add real captured test runner fixtures
- add real daemon integration tests
- download sahjhan binary before tests
- add real_daemon fixture for integration tests
- **ci:** add offline hook output schema validation
- add contract gate, sync check, and raise coverage to 80%
- add pytest markers for contract, hook_e2e, integration, and slow

## [0.131.5] - 2026-04-11

_Changes since v0.127.6_

### Added
- **hooks:** add pre-release gate for schema and smoke test
- **hooks:** add schema freshness gate against live docs
- **hooks:** add live Claude Code smoke test
- **hooks:** add hook output schema as single source of truth

### Fixed
- fix content truncation in pattern_brief and lens registry parser crash
- **ci:** add enforcement/hooks/ to coverage, mypy, and ruff config
- address defects found during adversarial review
- **hooks:** close bootstrap write-protection bypasses for cp -t, mv -t, and full-path commands
- **hooks:** resolve ruff lint issues in new test files
- **enforcement:** newline bypass, quiz gate error destruction, double-bump guard
- **enforcement:** correct hook protocol lies, dead code, and test schema errors
- **enforcement:** use Claude Code's actual hook output schema

### Changed
- **hooks:** rewire E2E validators to use hook_schema

### Documentation
- add hook smoke test and schema check to release checklist
- add hook validation hardening plan

### Infrastructure
- **hooks:** add regression tests for cp -t, mv -t, and full-path command bypasses
- update test badge to 1166
- **enforcement:** update all assertions to match correct hook schema

## [0.127.6] - 2026-04-11

_Hotfix release. v0.127.5 had runtime hook errors — upgrade immediately._

### Fixed
- **hooks:** `subagent_findings_check.py` was using PreToolUse output format (`{"continue": true, ...}`) for SubagentStop events, which require Stop format (`{"decision": "approve/block", ...}`). Caused Claude Code to report errors on every subagent completion.
- **enforcement:** `protocol_tracker.py` crashed with unhandled `RuntimeError` when the sahjhan daemon died mid-session. `write_cache`/`update_cache` raise on dead socket; now suppressed gracefully (daemon death is detected by `_daemon_lifecycle.py` on next call).
- **enforcement:** sahjhan binary version pin was stuck at 0.13.0 despite commit `72fc1a7` claiming v0.13.1. Updated `_resolve.py` version pin, checksums for all 4 platforms, `bin/.sahjhan-version`, and local binary.

### Added
- **tests:** E2E hook invocation test suite (`test_e2e_hook_invocation.py`, 18 tests) that simulates Claude Code's actual runtime path: reads `hooks.json`, expands `${CLAUDE_PLUGIN_ROOT}`, pipes realistic event JSON to each hook via subprocess, validates output schema per event type. Covers crash resilience (empty stdin, malformed JSON, missing fields), stderr noise detection, and full session lifecycle simulation.

### Infrastructure
- Update README test badge to 1138
- Update changelog for v0.127.5

## [0.127.5] - 2026-04-10

_Changes since v0.127.1_

### Fixed
- **skill:** fix doc gaps for snapshot, checkpoint, merge events
- **enforcement:** recon_complete gate checks recon_step, not recon_finding
- **enforcement:** add status-cache.json fallback to stop hook

### Infrastructure
- update README test badge count to 1120
- bump sahjhan binary to v0.13.1

## [0.127.1] - 2026-04-10

_Changes since v0.115.3_

### Added
- **enforcement:** add SAHJHAN_DAEMON_SOCKET env var override to _get_daemon_socket_path
- replace filesystem enforcement cache with daemon socket calls
- add implementation plan for enforcement state migration
- add design specs for enforcement state migration to daemon memory
- add unrecoverable-state hard gate and red flag to SKILL.md
- **enforcement:** fail-closed on primer auth failure
- **enforcement:** add daemon liveness check to stop hook
- **enforcement:** switch sahjhan bootstrap to allowlist model
- **enforcement:** upgrade sahjhan to v0.12.0
- update phase references for active-ledger simplification
- remove --ledger run-N from SKILL.md command reference
- **enforcement:** parse Ledger line from sahjhan v0.11.0 status output

### Fixed
- **enforcement:** remove dead filesystem cache write from _write_terminated_marker
- **enforcement:** use update_cache for atomic stall/commit updates in protocol_tracker
- **test:** ruff violations in mock daemon + eager _common import in fixture
- **test:** handle macOS AF_UNIX 104-char socket path limit in mock_daemon fixture
- **enforcement:** close 4 bugs found via adversarial review
- **enforcement:** close env var prefix bypass in shell command parsing
- **enforcement:** handle PermissionError in _is_process_alive
- **enforcement:** handle boolean flags in sahjhan subcmd extraction
- **enforcement:** update active-run comment to active-ledger in bootstrap
- **enforcement:** remove ledger plumbing from lens_quiz.py
- **enforcement:** remove ledger plumbing from protocol_tracker.py
- **enforcement:** remove ledger plumbing from bash_guard.py
- **enforcement:** remove ledger plumbing from post_tool_hook.py
- **enforcement:** remove ledger plumbing from pre_tool_hook.py
- **enforcement:** remove ledger plumbing from primer.py
- **enforcement:** remove active-run marker logic from _daemon_lifecycle.py
- **enforcement:** remove _active_ledger and write_active_run_marker from _common.py

### Documentation
- add implementation plan for issue #45 enforcement gaps
- add design spec for issue #45 enforcement gap closure
- add implementation plan for active-ledger simplification
- add design specs for active-ledger defaulting

### Infrastructure
- update README test badge count to 1119
- add regression test for issue #46 dynamic path bypass
- fix remaining test files for daemon-backed enforcement cache
- migrate existing tests to mock enforcement daemon fixture
- add MockEnforcementDaemon fixture for daemon-backed cache tests
- bump sahjhan version pin to 0.13.0
- update sahjhan version marker to 0.12.0
- fix lint issues and update test badge to 1079
- **validate-punchlist:** add in-process CLI tests for main()
- **pattern-brief:** add CLI and edge case tests
- **parse-lens-registry:** add CLI and edge case tests
- **impact-graph:** add in-process CLI tests and edge case coverage
- **hooks:** add in-process tests for _common.py uncovered functions
- update test badge count to 1033
- **enforcement:** fix tests broken by issue #45 changes
- update test badge count to 1019
- **enforcement:** remove stale active-run marker tests
- **enforcement:** upgrade sahjhan to v0.11.0 (active-ledger support)

## [0.115.3] - 2026-04-07

_Changes since v0.112.2_

### Added
- **holtz:** add deferral procedures to step-10 fix loop
- **enforcement:** add finding deferral to protocol and templates
- **enforcement:** add reproduction evidence validation script

### Fixed
- **enforcement:** rename misleading stale-path test for accuracy
- **enforcement:** don't kill daemon in awaiting_clear state
- **enforcement:** use shell builtins for repro evidence gate
- **enforcement:** background daemon start in phase-recon instructions

### Documentation
- add implementation plan for issue #43 stop hook daemon cleanup
- add design spec for issue #43 stop hook daemon cleanup fix
- add deferred finding protocol implementation plan
- add deferred finding protocol design spec
- update changelog for v0.112.2

### Infrastructure
- update test badge count to 1020
- **enforcement:** add failing tests for issue #43 daemon cleanup gating
- update .sahjhan-version marker to 0.10.0

## [0.112.2] - 2026-04-07

_Changes since v0.112.1_

### Fixed
- **enforcement:** background daemon start in phase-recon instructions

### Infrastructure
- update .sahjhan-version marker to 0.10.0

## [0.112.1] - 2026-04-07

_Changes since v0.107.0_

### Added
- **enforcement:** upgrade sahjhan to 0.10.0
- **enforcement:** stop hook allows stop on terminated audit
- **enforcement:** primer detects daemon death, no restart
- **enforcement:** daemon death terminates audit, never restarts
- **enforcement:** add terminated marker and init-pid helpers

### Fixed
- **enforcement:** fix doubled timezone suffix in terminated marker
- **enforcement:** fix Python 3.10 compat in _common.py

### Infrastructure
- update test badge count to 1013

## [0.107.0] - 2026-04-05

_Changes since v0.102.0_

### Added
- **enforcement:** bash_guard warns on daemon failure (#39)
- **enforcement:** post_tool_hook warns on daemon failure (#39)
- **enforcement:** pre_tool_hook fail-closed during active audits (#39)
- **enforcement:** daemon lifecycle blocks on failed restart (#39)
- **enforcement:** add exit_enforcement_error() shared utility (#39)

### Fixed
- **enforcement:** block Write/Edit to MANAGED_DATA paths (#39)

### Documentation
- add implementation plan for issue #39 dead daemon bypass fix
- add design spec for issue #39 dead daemon bypass fix

## [0.102.0] - 2026-04-05

_Changes since v0.96.4_

### Added
- add daemon start/stop to phase-recon and phase-finalize instructions (#37)
- **enforcement:** daemon cleanup in stop_hook, manual hint on block (#37)
- **enforcement:** stop daemon on finalized state in protocol_tracker (#37)
- **enforcement:** register daemon lifecycle hook in hooks.json (#37)
- **enforcement:** add daemon lifecycle PreToolUse hook (#37)

### Fixed
- **enforcement:** primer restarts daemon and retries context_reset (#37)

### Documentation
- add implementation plan for daemon lifecycle integration (#37)
- add design spec for daemon lifecycle integration (issue #37)

### Infrastructure
- fix ruff SIM105 and UP017 lint, update test badge to 985
- fix unused import in test_daemon_lifecycle and update test badge count

## [0.96.4] - 2026-04-05

_Changes since v0.96.3_

### Fixed
- **enforcement:** fix daemon socket, cwd threading, primer error handling (#35)

## [0.96.3] - 2026-04-04

_Changes since v0.96.1_

### Fixed
- **enforcement:** block rm/rmdir and .sahjhan writes via Bash
- **enforcement:** add awaiting_clear to stop-allowed states

### Infrastructure
- fix ruff UP017 lint and update test badge count

## [0.96.1] - 2026-04-04

_Changes since v0.93.5_

### Added
- organize case studies and incidents into separate doc collections
- add ARCHITECTURE.md capability inventory and SPEC-STATUS.md
- **enforcement:** upgrade to sahjhan 0.9.0 daemon-based vault and signing

### Fixed
- resolve ruff lint errors in jsonl_to_transcript.py

### Documentation
- add incident report for 2026-04-03 enforcement key theft

## [0.93.5] - 2026-04-02

_Changes since v0.93.1_

### Fixed
- **hooks:** remove Holtz-specific paths from transition gates
- **hooks:** primer injects context regardless of cache freshness
- **hooks:** stop hook blocks on missing enforcement cache
- **hooks:** handle shell redirects and export prefixes in command parsing

### Infrastructure
- upgrade sahjhan to 0.8.0

## [0.93.1] - 2026-04-02

_Changes since v0.93.0_

### Fixed
- **hooks:** use wildcard matchers so enforcement hooks actually fire

## [0.93.0] - 2026-04-01

_Changes since v0.90.5_

### Added
- **hooks:** gate commit_gate, primer, pre/post_tool_hook, bash_guard on enforcement freshness
- **hooks:** track last_sahjhan_cmd timestamp, skip stall on stale enforcement
- **hooks:** add is_enforcement_fresh() and last_sahjhan_cmd field

### Fixed
- **hooks:** rewrite stop_hook to use cache + freshness gate (fixes #24)

### Documentation
- update test badge count to 959
- add freshness-gated enforcement implementation plan
- add freshness-gated enforcement design spec

### Infrastructure
- **hooks:** update sahjhan integration tests for freshness-gated enforcement

## [0.90.5] - 2026-04-01

_Changes since v0.90.3_

### Fixed
- **hooks:** block stop in all non-terminal states, not just active work states
- **hooks:** upgrade sahjhan to v0.7.1, fixes concurrent ledger corruption

## [0.90.3] - 2026-04-01

_Changes since v0.90.1_

### Fixed
- **hooks:** use schema-valid "approve" for stop warn decision field
- **hooks:** resolve enforcement config via CLAUDE_PLUGIN_ROOT, warn on failure

## [0.90.1] - 2026-03-31

_Changes since v0.73.6_

### Added
- **holtz:** update README for sahjhan 0.7.0 runtime hooks
- **holtz:** remove write_guard.py and stop_gate.py, update all test references
- **holtz:** update hook registrations for sahjhan 0.7.0 thin wrappers
- **holtz:** add pre_tool_hook.py thin wrapper replacing write_guard.py
- **holtz:** add stop_hook.py with state blocking and premature completion detection
- **holtz:** add post_tool_hook.py with auto-record enrichment for all tool types
- **holtz:** add hooks.toml with TDD gate, completion blocker, stall monitors, and auto-recording
- **holtz:** add auto-recorded event types for tool use tracking
- **holtz:** upgrade sahjhan binary from 0.6.1 to 0.7.0
- **docs:** rewrite README for Sahjhan enforcement, lens scoping, and runs 17-30
- **holtz:** revise Step 14 lens rotation to use scope-aware gap-fill/focused sweeps
- **holtz:** update Justine J2 to reference lens scope field from registry
- **holtz:** front-load per-file and cross-file lenses into initial audit (Steps 7-8)
- **holtz:** add parse_lens_registry.py script for programmatic lens classification
- **holtz:** add lens_coverage_recorded event and sweep_type field for front-loaded audit
- **holtz:** add Scope field to lens registry for per-file/cross-file classification
- **holtz:** harden fix loop with checklist, read gate, and narration ban

### Fixed
- **tests:** exclude auto-recorded events from breadcrumb check, fix import sort
- **holtz:** update README counts and replace \s with [ \t] in parse_lens_registry regexes
- **enforcement:** include .sahjhan-version in version pin bump to 0.6.1
- **holtz:** ensure run ledger is created before findings are emitted

### Documentation
- add implementation plan for sahjhan 0.7.0 runtime hooks upgrade
- add design spec for sahjhan 0.7.0 runtime hooks upgrade

### Infrastructure
- commit sahjhan version marker and pre-existing plan file

## [0.73.6] - 2026-03-30

_Changes since v0.4.0_

### Added
- **enforcement:** add sahjhan binary self-bootstrap with checksum verification
- **enforcement:** upgrade templates and guards for sahjhan 0.6.1
- **enforcement:** add check_sweep_evidence.py for final sweep gate
- **enforcement:** add 5 new gate conditions for protocol integrity
- **enforcement:** use HMAC-authenticated events in lens_quiz.py
- **enforcement:** add HMAC event provenance helpers
- **enforcement:** add read-guard to _sahjhan_bootstrap.py
- **enforcement:** mark restricted event types and add new event types
- **enforcement:** add read-guard manifest to protocol.toml
- **skills:** split SKILL.md into phase-specific reference files
- **enforcement:** severity downgrade requires evidence path
- **enforcement:** add test_failed_before_fix event type
- **enforcement:** content validation for merge report
- **enforcement:** detect sleep as stalling in protocol_tracker
- **plans:** add Phase 1 and Phase 2 enforcement hardening implementation plans
- **enforcement:** upgrade sahjhan to v0.5.0, fix template rendering
- **enforcement:** upgrade sahjhan to v0.4.0, add args to gated transitions
- **enforcement:** upgrade sahjhan to v0.3.0, fix template interpolation
- **enforcement:** add hook registration safety net
- **enforcement:** add lens priming to primer hook
- **enforcement:** add SubagentStop lens quiz hook
- **enforcement:** add quiz gates to perspective and convergence transitions
- **enforcement:** add lens evidence checker module
- **enforcement:** add quiz bank validator script
- **enforcement:** add quiz event schemas to events.toml
- **enforcement:** extend bootstrap to block Read on enforcement/ paths
- **enforcement:** upgrade sahjhan to 0.2.1, switch gates to ledger queries
- **enforcement:** register pacing hooks in plugin-mode hooks.json
- **enforcement:** register pacing hooks in dev-mode settings
- **enforcement:** add protocol state line to primer hook
- **enforcement:** add commit_gate PreToolUse hook
- **enforcement:** add protocol_tracker PostToolUse hook
- **enforcement:** add protocol cache module for state-driven enforcement
- **enforcement:** add breadcrumb fields, new event types, query gates, and multi-ledger config
- **skill:** update SKILL.md to reference Sahjhan enforcement commands
- **enforcement:** update hooks.json to use Sahjhan-backed enforcement hooks
- **enforcement:** add Sahjhan binary vendoring and install script
- **enforcement:** add Sahjhan hook scripts
- **enforcement:** add Tera templates for STATUS.md, PUNCHLIST.md, SUMMARY.md
- **enforcement:** add Holtz protocol definition as Sahjhan TOML config
- **profiler:** wire up pricing module — dollar costs now computed
- **skill:** integrate cold file sweep into recon pipeline
- **pattern:** add numeric-precision-exhaustion pattern
- **pattern:** add cross-language-dead-interface pattern
- **pattern:** add RT constraint and escape-hatch variants to concurrency-violation
- **lens:** extend 4 lenses for Issue #5 blind spot coverage
- **skill:** add terminal output format reference for structured run output
- **skill:** update antipattern count from 12 to 17
- **lenses:** add concurrency, resource-lifecycle, idempotency, observability lenses
- **patterns:** add 5 test antipatterns (items 13-17)
- **patterns:** add 8 bug patterns from consolidated-additions spec
- update agent definitions to step numbering
- update diagram .dot files to step numbering and re-render SVGs
- update scripts and hooks to step numbering
- rewrite justine-skill.md to J0-J6 step numbering
- update all reference docs to step numbering
- rename profiler phase detection to step detection
- update recon-procedures.md with step numbering
- rewrite STATUS.md template to Step 0-20 numbering
- rewrite SKILL.md process flow to Step 0-20
- add quick start, badges, research artifact, and cross-harness docs to README
- **scripts:** add changelog generator from conventional commits
- add convergence gate and primer hooks to enforce loop-until-converged
- add commit-msg hook with automatic version bumping from conventional commits
- add commit-msg hook with automatic version bumping from conventional commits
- **token_profiler:** add Run 14 integration tests and profile artifacts
- **token_profiler:** add Run 14 integration tests and profile artifacts
- **token_profiler:** add Holtz profiler plugin with phase detection and 24 tests
- **token_profiler:** add Holtz profiler plugin with phase detection and 24 tests
- **token_profiler:** add cyberpunk HTML viewer with 5 interactive views
- **token_profiler:** add cyberpunk HTML viewer with 5 interactive views
- **token_profiler:** add CLI module with arg parsing, plugin loading, and pipeline orchestration
- **token_profiler:** add CLI module with arg parsing, plugin loading, and pipeline orchestration
- **token_profiler:** add markdown report generation with 33 tests
- **token_profiler:** add markdown report generation with 33 tests
- **token_profiler:** add pricing module with model lookup and cost computation
- **token_profiler:** add pricing module with model lookup and cost computation
- **token_profiler:** add analysis pipeline (stages 2-5) with 36 tests
- **token_profiler:** add analysis pipeline (stages 2-5) with 36 tests
- **token_profiler:** add JSONL extraction module with 39 tests
- **token_profiler:** add JSONL extraction module with 39 tests
- **token_profiler:** add package scaffold, data models, and plugin protocol
- **token_profiler:** add package scaffold, data models, and plugin protocol
- **scripts:** add session-to-cast.py for any Claude Code session
- **scripts:** add session-to-cast.py for any Claude Code session
- **skill:** dispatch subagent for architecture baseline update post-convergence
- **agents:** add merge-agent for deterministic punchlist merging
- **skill:** use filtered punchlist reads in Phases 4-6 convergence loop
- **scripts:** add CLI for compact brief, update skill subagent briefs
- **scripts:** add --filter-status, --resolved-before, --render CLI flags
- **scripts:** set structured as default compact format (empirical eval deferred)
- **scripts:** add render_items for filtered punchlist markdown output
- **skill:** update Justine dispatch prompt for inherited recon mode
- **scripts:** implement three candidate compact formats for pattern brief
- **skill:** add inherited recon mode to Justine for parallel dispatch
- **scripts:** add filter_items with status and recency filtering
- **scripts:** add pattern brief parser for compact output
- **scripts:** add resolution_order tracking to PunchlistItem
- add public-contract lens and CI recon step
- **lenses:** add temporal-protocol lens
- **lenses:** add semantic-fidelity lens

### Fixed
- **enforcement:** bump sahjhan version pin from 0.5.0 to 0.6.1
- **enforcement:** add settings.local.json.example for dev-mode setup
- **tests:** skip settings.local.json test when file not present
- **enforcement:** switch all hooks from sahjhan_binary to ensure_sahjhan
- **enforcement:** use ensure_sahjhan in bootstrap hook for auto-download
- **enforcement:** fix test isolation and lint in bootstrap tests
- **enforcement:** replace rowid with seq in iteration_boundary gate SQL
- **enforcement:** gate iteration_boundary on pattern analysis after 3+ fixes
- **docs:** remove exact LOC count from README prose to stop recurring drift
- **docs:** update test count and LOC in README badge and prose
- **hooks:** block brace expansion in read guard glob detection
- **hooks:** block glob patterns that bypass read guards for session.key
- **hooks:** detect suffixed sleep notation in gaming detector
- **tests:** replace or-disjunction with specific additionalContext assertion
- **tests:** make profiler integration test path configurable via env var
- **hooks:** handle env-prefix git commits and bare sahjhan binaries
- **scripts:** extract shared _longest_prefix_match in pricing.py
- **enforcement:** reject empty-section merge reports
- **docs:** update prediction accuracy from 65%/38% to ~69%/~45%
- **hooks:** deduplicate platform triple into _resolve.platform_triple
- **hooks:** narrow _get_session_key_path exception handler
- **tests:** add badge URL validation to README metrics test
- **hooks:** anchor _ANSWERS_RE to reject fence opener lines
- **hooks:** derive stop_gate allow-list from principle, not ad-hoc
- **hooks:** also allow stop from recon state
- **hooks:** allow stop from idle state for clean between-run exits
- **hooks:** skip manifest verify for sahjhan commands in bash_guard
- **hooks:** token-match sahjhan subcommands, deduplicate managed file lists
- **hooks:** require all segments be sahjhan in is_sahjhan_cmd
- **docs:** correct README run count, line count, and circuit breaker claims
- **skill:** correct Phase Index state names and CLI examples
- **hooks:** close bash write bypass, add curl/wget coverage, mask fenced blocks in quiz
- **hooks:** wire _sahjhan_bootstrap to Bash PreToolUse matcher
- **tests:** replace rubber stamp assertions with value checks in test_lists_sessions
- **skill:** add required fields to SKILL.md CLI examples
- **docs:** update stale README badges and line counts
- **scripts:** correct has_unclosed_fence false positive on closing-fence-at-EOF
- **tests:** remove 10 tautology tests from hook test suite
- **enforcement:** narrow broad exception in _read_perspectives_total
- **ci:** enforce 60% coverage gate in CI matching local requirement
- **hooks:** extend subagent findings check to match .json/.jsonl/.toml/.txt
- **enforcement:** distinguish score_answers count mismatch from all-stale
- **enforcement:** harden Bash write guard against bypass vectors
- **enforcement:** symbol-anchored quiz freshness check
- **enforcement:** pass ledger to _get_session_key_path for correct HMAC key
- **docs:** update badge test count from 817 to 847
- **enforcement:** case-insensitive bash guard for read-protected paths
- **enforcement:** populate cache perspective from parse_status_text
- **enforcement:** three component-lens fixes from Run 26 sweep
- **enforcement:** guard per-ledger session keys from agent read access
- add missing pytest import in test_sahjhan_integration.py
- **enforcement:** block sed -i, perl -pi, and patch writes to protected paths
- **test:** remove bare except KeyError in 200-node round-trip test
- **enforcement:** prevent is_git_commit false positives on echo/comments
- **test:** rename misleading rubber-stamp test and add keyword check test
- **enforcement:** show correct error for answer count mismatch in lens quiz
- **enforcement:** reject unknown severity values in check_severity_change.py
- **enforcement:** count only post-sweep file reads in check_sweep_evidence.py
- **enforcement:** guard record_authed_event calls in lens_quiz.py against missing session key
- **enforcement:** active-run marker must use full ledger name, not template name
- **enforcement:** fix ledger_template resolution for STATUS.md and PUNCHLIST.md renders
- **docs:** update stale README metrics and run counts
- **enforcement:** reject null bytes in HMAC event proof fields
- resolve ruff lint violations from Phase 1 implementation
- **enforcement:** unconditional commit blocking in fix_loop state
- **enforcement:** use authenticated events for context_reset in primer
- **tests:** resolve ruff lint violations in new test files
- **enforcement:** primer injects binary path and active ledger
- **enforcement:** hard-block commits when pattern analysis overdue
- **docs:** update badge URL to match 774 test count (PAT-005)
- **enforcement:** update quiz-bank entry for _REQUIRED_NODE_KEYS (BH-017)
- **enforcement:** extract current_perspective from sahjhan status output (BH-018)
- **scripts:** add 'id' to ImpactGraph._REQUIRED_NODE_KEYS (BH-017)
- **enforcement:** invert SEC-007 transcript format detection logic (BH-016)
- **docs:** correct fabricated prediction accuracy stats and Run 1 narrative (BH-014, BH-015)
- **enforcement:** parse available transitions from sahjhan status output (BH-013)
- **enforcement:** eliminate bootstrap Bash redirect false positives (BH-008)
- **tests:** resolve Justine merge findings BH-009 BH-010
- **tests:** resolve 7 Holtz Run 25 findings
- restore dev-mode hook registration in install-hooks.sh
- remove dev-mode enforcement hooks and coverage from default pytest
- **tests:** fix mock binary tests using file-based status output
- **enforcement:** replace hand-rolled TOML parser with tomllib
- **enforcement:** deterministic quiz selection and cp/mv bypass guard
- **enforcement:** guard against missing answer key and empty options
- **tests:** replace source-string matching tests with behavioral tests
- **docs:** update stale README numeric claims
- **enforcement:** correct stale --json references in hook docstrings
- **tests:** update quiz integration test to JSONL transcript format
- **audit:** resolve Run 24 findings BH-001 BH-002 BH-004 BH-005 BH-006 BH-007 BH-009 BH-010 BH-011
- **enforcement:** amend detection, substring bypass, quiz shuffle, json parsing, encoding
- **enforcement:** parse JSONL transcript format in lens_evidence (BH-029)
- **enforcement:** pattern advisory gate, stale quiz edge case, evidence test format (CON-002, CON-003)
- **profiler:** fix _inject_computed_properties JSON path, add encoding (BUG-COMP-001, DF-002, DF-006)
- **enforcement:** guard plugin loader, active_ledger TOCTOU, quiz dedup (F-EP-001, CON-003, IDP-001)
- **enforcement:** read perspectives_total from protocol.toml (BH-019)
- **enforcement:** guard Bash redirections to protected paths (BH-016)
- **tests:** add value assertions to TestSectionsPresent tests (BH-010)
- **hooks:** add CRLF normalization to mask_fenced_blocks (BH-015)
- **docs:** update README "What's inside" counts (BH-004)
- **enforcement:** fix substring match in is_git_commit, empty freshness bypass (BH-013, BH-014)
- **enforcement:** exclude TDD commands from stall counter (BH-012)
- **enforcement:** narrow lens_evidence filter to docs/ and quiz-bank only (BH-007)
- **enforcement:** add encoding=utf-8 to all open() calls (PAT-006)
- **docs:** update README metrics after Run 23 audit (BH-001, BH-002, BH-003)
- **profiler:** wire --pricing FILE through to pricing pipeline (BH-011)
- add encoding=utf-8 to extract.py _read_jsonl open()
- **docs:** update README metrics after Run 22 audit
- **enforcement:** path detection, atomic cache write, assert safety
- **enforcement:** use path component matching in lens_evidence filter
- **enforcement:** read event dict in stop_gate.py for correct cwd
- **enforcement:** accept 1-5 quiz answers, validate length in score_answers
- **enforcement:** resolve mypy errors in lens_quiz.py
- resolve _common import collision in test suite, update README metrics
- **docs:** update README metrics after parallel task completion
- **enforcement:** workaround filter template gap in lens_rotate gate
- **enforcement:** workaround template interpolation gaps in gates
- **tests:** add mock-binary tests for enforcement hooks (BH-010)
- **enforcement:** add missing hooks to dev-mode settings, update baseline
- **docs:** update README metrics after enforcement hooks
- **tests:** unconditional assertion, machine_specific marker, pytest config
- **migration:** add fence masking and fix greedy regex in migrate_legacy.py
- **docs:** update README hooks section, counts, badges, and architecture baseline
- **enforcement:** remove CLAUDE_PLUGIN_ROOT from gates, fix mypy duplicate module
- **enforcement:** correct primer CLI arg format, fix PermissionError in all hooks
- **enforcement:** correct bash_guard CLI arg format and add required fields
- **enforcement:** narrow write_guard to managed files only, fix path prefix collision
- **enforcement:** resolve BH-002 and BH-005 — fix gate cmd paths and syntax
- **enforcement:** resolve BH-003 and BH-006 — upgrade to sahjhan v0.1.1, rewrite templates
- **enforcement:** resolve BH-001, BH-004, BH-007 from shakedown Run 21
- **enforcement:** align TOML config with Sahjhan v0.1.0 type system
- **profiler:** inject computed @property fields into profile.json
- **profiler:** pass milestones to subagent session profiles
- **viewer:** rename Turn Table column from "Remaining" to "Context"
- **impact-graph:** replace error sentinel dicts with proper exceptions
- **convergence:** count_items raises FileNotFoundError instead of sys.exit
- update README reference docs count from 17 to 18
- update README counts for new patterns and lenses
- resolve remaining punchlist items from Run 18 audit
- **hooks:** align mask_fenced_blocks with CommonMark spec
- update remaining old recon file paths in punchlist formats
- **skill:** add rationalization red flag for rapid-fire convergence gaming
- **scripts:** reject rapid-fire convergence checker calls (60s minimum between iterations)
- **scripts:** remove unused masked_lines variable in parse_brief
- **hooks:** track fence character count in mask_fenced_blocks for CommonMark compliance
- **scripts:** use line-based extraction in parse_brief to fix offset divergence
- resolve 9 defects found in Holtz run 15 audit
- replace commit-msg hook with post-commit for reliable version bumping
- resolve ruff lint errors in merge-session-cast.py
- resolve ruff lint errors in merge-session-cast.py
- pass full test suite, lint, and type checks
- pass full test suite, lint, and type checks
- remove hardcoded paths, fix ruff lint errors
- remove hardcoded paths, fix ruff lint errors
- **hooks,scripts:** document path matching design, distinguish stall vs regress
- **hooks,scripts:** document path matching design, distinguish stall vs regress
- **tests:** expand README metrics test to validate all 9 fields
- **tests:** expand README metrics test to validate all 9 fields
- **scripts:** mask code fences and fix \s regex in parse_brief
- **scripts:** mask code fences and fix \s regex in parse_brief
- **plugin:** resolve 4 audit findings from Holtz run 13

### Changed
- **enforcement:** remove old hooks replaced by Sahjhan enforcement
- **skill:** implement Phase 2 token optimizations
- **skill:** route Step 7/8 audit subagents to Sonnet
- **skill:** add ENABLE_TOOL_SEARCH guidance to Context Survival Protocol
- **skill:** add tool call batching and terse narration directives
- **references:** trim merge-protocol.md to rules-only, cross-reference examples

### Documentation
- update changelog version to 0.73.5
- add v0.73.3 release notes
- add Sahjhan enforcement engine design specs and plans
- add Run 25 post-mortem and enforcement hardening design spec
- case study — AI agent auditing its own code and designing enforcement against itself
- lens enforcement implementation plan
- lens enforcement design spec
- protocol enforcement implementation plan — 8 tasks, TDD
- protocol enforcement design spec — state-driven pacing hooks
- implementation plans for sahjhan v0.2.0 and holtz JSONL migration
- JSONL + DataFusion design specs for sahjhan v0.2.0 and holtz migration
- Sahjhan shakedown Run 21 — 7 findings from first enforced audit
- complete Run 20 post-convergence — SUMMARY, baseline, living punchlist
- fix Task 11 title — patterns are auto-discovered at runtime
- add Issue #5 implementation plan
- address spec review findings for Issue #5 design
- add Issue #5 lens/pattern integration design spec
- add consolidated-additions design spec and implementation plan
- add convergence enforcement design spec and Run 18 post-mortem
- update showcase and profiling playbook to step numbering
- update README to step numbering
- address plan review findings — add convergence hooks, missing tests
- add implementation plan for flattening step numbering
- address spec review findings for flatten-steps design
- add design spec for flattening phase numbering to Step 0-20
- add release workflow plan and design spec
- fix overstated prediction accuracy and add Run 15 narrative
- add community docs and GitHub templates
- update README test and line counts
- update README test and line counts
- add CLAUDE.md with branch model and release workflow
- add CLAUDE.md with branch model and release workflow
- add merged asciinema cast of GPU race discovery session
- add merged asciinema cast of GPU race discovery session
- add Holtz bug-hunting showcase and GPU race case study
- add Holtz bug-hunting showcase and GPU race case study
- add token profiling analysis playbook and optimization plans
- add token profiling analysis playbook and optimization plans
- add token profiling playbook for standalone session profiling
- add token profiling playbook for standalone session profiling
- add token profiler design spec and implementation plan
- add token profiler design spec and implementation plan
- fix walkthrough token counts to match session logs
- fix walkthrough token counts to match session logs
- **readme:** add run 14 asciinema recording and walkthrough link
- **readme:** add run 14 asciinema recording and walkthrough link
- tokens only in .cast (no costs), append full SUMMARY.md
- tokens only in .cast (no costs), append full SUMMARY.md
- add design doc for terminal output improvements
- add design doc for terminal output improvements
- condense asciinema to Claude Code collapsed view
- condense asciinema to Claude Code collapsed view
- replace synthesized asciinema with real session history
- replace synthesized asciinema with real session history
- replace estimated token counts with real data from session logs
- replace estimated token counts with real data from session logs
- add run 14 showcase — asciinema, walkthrough, and diagram
- add run 14 showcase — asciinema, walkthrough, and diagram
- complete Holtz run 14 — 8 findings, all resolved
- complete Holtz run 14 — 8 findings, all resolved
- remove 9 orphan nodes from impact graph
- remove 9 orphan nodes from impact graph
- update impact graph for current codebase state
- update impact graph for current codebase state
- **readme:** update for v0.4.0 — new lens descriptions, inherited recon, run 13
- add implementation plans for token context optimizations
- **scripts:** update validate_punchlist.py usage docs for filter flags
- **skill:** add merge-examples.md to references list
- **agents:** update Justine agent definition for inherited recon
- **references:** extract merge protocol worked examples to separate file
- update README and diagrams for 9-lens registry

### Infrastructure
- untrack .claude/settings.local.json
- gitignore bootstrap artifacts and add implementation plan
- commit run 30 holtz state and archived runs
- **hooks:** add in-process tests for subagent_findings_check coverage
- **enforcement:** add live quiz bank validation test (BH-017)
- **enforcement:** add lens quiz integration tests
- **enforcement:** add integration tests for protocol pacing
- add enforcement/hooks/ to mypy check paths (E13)
- **enforcement:** add Sahjhan integration tests, update hook tests for cutover
- **integration:** add gate↔canonical parser agreement test
- archive run 17 and update run 18 audit state
- update integration test to step-based label assertions
- update hook tests to step numbering
- run 17 audit state — incomplete, see post-mortem
- update run 16 audit state and recon artifacts
- archive run 15 audit artifacts
- add .coverage to .gitignore
- add release workflow for automatic tagging and GitHub Releases
- add release workflow for automatic tagging and GitHub Releases
- add dev branch to CI triggers
- add dev branch to CI triggers
- add install-hooks script for git hook setup
- add install-hooks script for git hook setup
- remove .claude/ from git tracking
- **scripts:** add CI-safe structural tests for compact formats

## [0.73.5] - 2026-03-30

_264 commits since v0.4.0 — this is a massive release._

### Sahjhan Enforcement Engine

Holtz now ships with **Sahjhan**, a dedicated protocol enforcement binary that
prevents the auditing agent from cutting corners, gaming convergence, or skipping
steps. This is the single largest addition since Holtz's creation.

- Full state-machine protocol defined in TOML with gated transitions, ledger
  queries, and Tera-templated output (STATUS.md, PUNCHLIST.md, SUMMARY.md)
- **HMAC-authenticated event provenance** — every protocol event is
  cryptographically signed so the agent cannot fabricate audit history
- **Lens quiz gates** block perspective and convergence transitions until the
  agent demonstrates it actually read the code through each analytical lens
- **Commit gate** blocks commits during fix-loop state when pattern analysis is
  overdue, preventing premature "done" claims
- **Stop gate** prevents the agent from exiting mid-run without completing the
  protocol
- **Bash write guard** blocks writes to protected paths (sed -i, perl -pi,
  patch, redirects, curl/wget) and detects brace-expansion and glob bypasses
- **Read guard** prevents the agent from reading its own enforcement internals
- **Sleep/stalling detector** catches convergence-gaming tricks like injecting
  sleeps between iterations
- **Self-bootstrapping binary** — Sahjhan downloads and verifies itself via
  SHA-256 checksum on first run; no manual install needed
- Upgraded through 7 versions (v0.1.0 → v0.6.1) during development, each
  hardened by findings from real audit runs
- Multi-ledger support with JSONL event storage and DataFusion queries

### Token Profiler

A new standalone tool for analyzing Claude Code session token usage, shipped as
a separate package within the repo.

- JSONL session extraction with full turn-by-turn token accounting
- 5-stage analysis pipeline: extraction → conversation modeling → phase
  detection → pattern recognition → cost computation
- Model-aware pricing with per-token dollar cost breakdowns
- Markdown report generation and cyberpunk-themed interactive HTML viewer
- Holtz-specific plugin for detecting audit phases in profiler output
- CLI with plugin loading, arg parsing, and pipeline orchestration

### New Bug Patterns and Lenses

Holtz's analytical coverage expanded significantly:

- **17 bug patterns** (up from 12) — added numeric-precision-exhaustion,
  cross-language-dead-interface, RT constraint and escape-hatch variants for
  concurrency-violation, plus 5 test-specific antipatterns
- **10 analytical lenses** (up from 6) — added concurrency, resource-lifecycle,
  idempotency, and observability lenses; extended 4 existing lenses for blind
  spot coverage identified in Issue #5
- Cold file sweep integrated into recon pipeline — files untouched by recent
  commits now get explicit audit attention

### Step Numbering

Complete rewrite of the process flow from nested phase numbering to a flat
Step 0–20 sequence. Affects SKILL.md, all reference docs, STATUS.md templates,
agent definitions, hooks, scripts, diagrams, and tests. Makes the protocol
easier to follow and enforce.

### Performance

- Phase 2 token optimizations reduce context consumption during long runs
- Audit subagents (Steps 7/8) now route to Sonnet for faster, cheaper execution
- Tool call batching and terse narration directives cut overhead tokens
- ENABLE_TOOL_SEARCH guidance added to Context Survival Protocol

### Security Hardening

Over 30 targeted fixes to enforcement hooks, mostly discovered by Holtz auditing
itself:

- Bash guard hardened against bypass vectors (brace expansion, glob patterns,
  env-prefix commands, fenced code blocks)
- Read guard extended to block glob-based access to session keys
- HMAC event fields validated against null-byte injection
- Case-insensitive path matching in bash guard
- Deterministic quiz selection to prevent answer-shopping

### Developer Experience

- **Quick start guide** and badges in README
- **Changelog generator** from conventional commits
- **Post-commit hook** for automatic semver bumping
- **Convergence gate and primer hooks** enforce loop-until-converged behavior
- Community docs and GitHub issue/PR templates
- 30 completed self-audit runs archived with full artifacts

### Fixed

Too many individual fixes to list (140+ fix commits). Highlights:

- Impact graph now raises proper exceptions instead of error sentinel dicts
- Convergence counter raises FileNotFoundError instead of calling sys.exit
- CommonMark-compliant fence masking with CRLF normalization
- Profiler computed properties correctly injected into profile JSON
- 10 tautology tests removed from test suite, replaced with value-checking
  assertions
- Coverage gate enforced at 60% in CI, matching local requirements
