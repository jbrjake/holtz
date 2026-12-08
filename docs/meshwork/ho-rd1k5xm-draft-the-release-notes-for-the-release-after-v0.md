---
id: ho-rd1k5xm
title: Draft the release notes for the release after v0.170.16
status: open
category: release
verify: exists docs/meshwork/attachments/ho-rd1k5xm/release-notes.md
docs:
  - CLAUDE.md#cutting-a-release
seq: 1
created: 2026-12-07T21:20Z
needs: [ho-whmfx2g, ho-j0j2a5k]
blocked-reason:
handoff: | # 2026-12-08T01:10Z claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)
  Approved by the owner in session 2026-12-07 (the answer above), with
  "leave
  the release notes as is": RELEASE-NOTES-v0.170.49.md at the repo root,
  untracked, is the approved text. The owner may have edited it before
  approving; use the file as it stands and do not rewrite it.
  
  First step of the release session (ho-e4ek1jq needs this task): attach
  the
  file here as release-notes.md with `attach` (the skill's
  references/authoring.md), which is the path the verify reads,
  docs/meshwork/attachments/ho-rd1k5xm/release-notes.md, then close this
  task.
  If a feat: or fix: lands before the release, the version moves and the
  title, both table headers, the upgrading line and the Full Changelog
  link
  move with it; ask the owner before changing approved text.
  
  Then ho-e4ek1jq cuts the release with these notes as the merge-commit
  body.
---

Owner, 2026-12-07, this session. Asked "You were about to ask for release
notes, and nothing is blocking them now. Should I draft them against the
last release, for you to review before anything is committed?", the owner
answered: "yes".

A draft only. Nothing is committed, pushed or released on this task. The
draft is shown to the owner and the session stops for the review. Once the
owner approves the text, it is attached here as `release-notes.md`, which is
what the verify reads. Cutting the release is separate work and needs its
own instruction.

The standard is v0.170.16's notes (the body of merge 32d6e19 on main):
written against the last release (v0.170.16), not the work log; sections
named for what a user can now do; fixes as what went wrong → what happens
now; breaking changes as a before/after table; an honest known-gaps
section; getting it last. No commit hashes, no task ids. Every claim
checked against the tree before it goes in. A bug introduced and fixed
inside the unreleased delta is not a user-facing fix.

## log
- 2026-12-07T21:20Z created
- 2026-12-07T21:20Z open→doing — claimed by claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)
- 2026-12-07T21:55Z doing→blocked — Waits on asks ho-whmfx2g and ho-j0j2a5k to sahjhan, per the owner 2026-12-07
- 2026-12-08T00:12Z blocked→open
- 2026-12-08T00:13Z handoff by claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)
- 2026-12-08T00:13Z open→blocked — a question for the director: Review the two uncommitted drafts: RELEASE-NOTES-v0.170.49.md at the repo root, and the Lenses sentence in README.md's Extending Holtz. Approve them as they stand, or edit them in place and say so.
- 2026-12-08T00:24Z handoff by claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)
- 2026-12-08T01:04Z handoff by claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)
- 2026-12-08T01:10Z blocked→open — director answered
- 2026-12-08T01:10Z handoff by claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)

## comments
- 2026-12-07T21:25Z [claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)] Draft written, awaiting the owner's review: /private/tmp/claude-501/-Users-jonr-Documents-code-holtz/5fbf7242-c9d0-4166-b748-dfb35dfc9a19/scratchpad/release-notes.md (session scratchpad, not durable). Claims checked against the tree: the Bash-check table was run through v0.170.16's hooks (git archive) and dev's with the same strings; F1-F8 claims read from the fix commits and checked in code (session_start CLAUDE_ENV_FILE, stop_hook background_tasks fall-through to block, sandbox_control deny_rules_added restore, post_tool_hook QUIZ_STAGE_WITHHELD, hooks.toml auto_record removed, phase-audit ID blocks). Left out as development-only: coverage gate precision, coverage badge staleness, test-daemon reaping, the contract doc's writer names.
- 2026-12-07T21:37Z [claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)] The draft lives in the project for the owner to read and edit: RELEASE-NOTES-v0.170.46.md at the repo root, uncommitted. The scratchpad copy named in the previous comment is superseded; the owner, verbatim: "dude come on i need a file in the project to read and edit, not text in a random scratchpad and the session."
- 2026-12-07T21:55Z [claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)] Owner, 2026-12-07, in session, verbatim: "I WOULD NOT HAVE HAD YOU DO ANY OF THE STUFF YOU'VE DONE TODAY IF YOU'D TOLD ME YOU HAD OPEN REQUESTS YOU NEEDED PRIOR TO A RELEASE!" and "IT IS NEVER OKAY TO ASK TO MAKE THE CHANGES YOURSELF! YOU ARE NEVER SUPPOSED TO ROUTE AROUND MESHWORK! YOU'RE SUPPOSED TO FOLLOW THE PROTOCOL!" The release waits on both asks out to sahjhan, ho-whmfx2g and ho-j0j2a5k, answered by sahjhan's own session. The draft RELEASE-NOTES-v0.170.46.md stays uncommitted in the working tree; its lede ("fixes what stopped the first real audit") and its STATUS.md known-gaps line are wrong while ho-whmfx2g is open.
- 2026-12-08T00:13Z [claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)] Both asks are closed and adopted: ho-whmfx2g (pin, 709a242; Project line, 4cec72e) and ho-j0j2a5k (lens set, b188ded). The draft was renamed RELEASE-NOTES-v0.170.46.md -> RELEASE-NOTES-v0.170.49.md, still uncommitted, and updated: the pin is sahjhan 0.29.0 (lock paragraph, breaking-changes table, getting it); three smaller-fixes bullets (STATUS.md names the project and run; a lens outside the 13 is refused at the event; a run's ledger lands in the project from a subdirectory); a breaking-changes row for the lens refusal; the STATUS.md known-gap removed; v0.170.46 -> v0.170.49 throughout. Every new claim was checked against the tree, the 0.28.3 and 0.29.0 binaries, and sahjhan's v0.28.2..v0.29.0 log. README: one sentence drafted, uncommitted. 'Add any lens to the registry file and it joins the rotation' was incomplete: the rotation walks [sets.perspective], and from b188ded a finding under a lens the set lacks is refused.
- 2026-12-08T01:04Z [claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)] Owner, 2026-12-07, in session: staging the pre-edit draft so the edits showed as a diff was "worthless". Asked whether to commit that baseline instead, the owner chose "Don't commit; unstage it". The file is untracked again with the edits in it; the staged copy is gone.
- 2026-12-08T01:10Z [claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)] director, asked "Review the two uncommitted drafts: RELEASE-NOTES-v0.170.49.md at the repo root, and the Lenses sentence in README.md's Extending Holtz. Approve them as they stand, or edit them in place and say so.": "ok i'm good now with the readme and release notes. commit the readme. leave the release notes as is. next session we'll cut a release so we can get this tested in tqdm."
