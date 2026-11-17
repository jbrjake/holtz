---
id: ho-w0gs9mn
title: Rename Justine's summary file so the harness lets her write it
category: fixes
seq: 16
parent: "ho-z4x8jgy"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f5-the-harness-refuses-the-justine-summary-file
verify: "all(lacks skills/holtz/references/phase-audit.md /Report completion by writing docs\\/holtz\\/justine\\/SUMMARY\\.md/, contains skills/holtz/references/phase-audit.md /docs\\/holtz\\/justine\\/JUSTINE-SUMMARY\\.md/)"
status: open
created: 2026-10-22T18:05Z
handoff: |
  Not started. It waits on the owner's choice between two routes, put to
  Jon on 2026-10-28.
  
  **Established** (comment of 2026-10-28, Claude Code 2.1.312). The Write
  tool
  refuses a subagent Write when the basename matches
  `/^(REPORT|SUMMARY|FINDINGS|ANALYSIS).*\.md$/i`. The directory plays no
  part.
  Confirmed in the binary and by a probe subagent over 12 names.
  
  **Route A, rename.** Give Justine's file a basename outside the pattern,
  for
  example `docs/holtz/justine/JUSTINE-SUMMARY.md`, in `phase-audit.md:15`,
  `justine-skill.md:54/151/174/193`, `status-file-format.md:42` and
  `recommendation-escalation.md:11`. It keeps working only while the
  harness's
  regex stays as it is.
  
  **Route B, the body's default.** Justine returns the summary as her
  final
  report, and the orchestrator writes `docs/holtz/justine/SUMMARY.md` from
  it, so
  the prior-run check at `justine-skill.md:151` still finds it.
  
  Either is a skill-file change. It needs contract tests and
  `python3 scripts/contract_gate.py` in the same commit, typed `fix:`. The
  verify
  wants the dispatch prompt's "Report completion by writing
  docs/holtz/justine/SUMMARY.md" gone from phase-audit.md.
---
Claude Code 2.1.305 refused Justine's `Write` of
`docs/holtz/justine/SUMMARY.md` with `Subagents should return findings as text,
not write report files.` Three skill files tell her to write it: the dispatch
prompt (`references/phase-audit.md:15`), `references/justine-skill.md:54` and
`references/status-file-format.md:42`. `justine-skill.md:151` also reads the
file's existence as "a prior run completed".

First establish, against the installed binary, what the harness keys the
refusal on: file name, extension, directory, or every Write from a background
subagent. If the trigger is narrow enough for holtz to avoid, raise that before
choosing. Otherwise the default is that Justine returns the summary as her
final report and the orchestrator writes `SUMMARY.md` from it, so the
prior-run check still finds it.

A skill-file change means contract tests and `python scripts/contract_gate.py`
in the same commit, typed `fix:`.

## log
- 2026-10-22T18:05Z created
- 2026-10-28T18:27Z handoff by claude (cd1d3326-43d1-4d8b-a276-33c92bd6d6ba)

## comments
- 2026-10-28T17:48Z [claude (cd1d3326-43d1-4d8b-a276-33c92bd6d6ba)] Trigger established against the installed binary, Claude Code 2.1.312 (`~/.local/share/claude/versions/2.1.312`), by reading it and by running it.
  
  **Read.** The Write tool's `validateInput` refuses when the caller is a subagent and the target's basename matches a fixed regex:
  
      if(s.agentId&&/^(REPORT|SUMMARY|FINDINGS|ANALYSIS).*\.md$/i.test(nzo(G)))
        return a("tengu_subagent_md_report_blocked",…),{result:!1,message:"Subagents should return findings as text, not write report files. …",errorCode:5}
  
  There is one such check, and it is in Write. The binary's other copy of the strings is its bytecode string table.
  
  **Run.** A subagent spawned from this session wrote `probe` to twelve paths under the scratchpad, one Write each.
  - Refused: `docs/holtz/justine/SUMMARY.md`, `summary.md`, `SUMMARY-2.md`, `Summary.MD`, `REPORT.md`, `FINDINGS-run1.md`, `ANALYSIS.md`.
  - Written: `JUSTINE-SUMMARY.md`, `SUMMARY.txt`, `SUMMARY/notes.md`, `status.md`.
  
  So the check reads the basename, ignores case, and covers only `.md` names that start with one of the four words. The directory plays no part.
  
  **This is the narrow case the body says to raise before choosing.** Renaming Justine's file avoids the refusal, for example `docs/holtz/justine/JUSTINE-SUMMARY.md`, or any basename outside the pattern. The rename would carry to `phase-audit.md:15`, `justine-skill.md:54/151/174/193`, `status-file-format.md:42` and `recommendation-escalation.md:11`. The other route is the body's default: Justine returns the summary as her final report, and the orchestrator writes `SUMMARY.md`. A rename keeps working only while the harness's regex stays as it is. The default does not depend on it. Not started; this waits on the owner's choice.
  
  In the same skill files, only Justine's file matches. Holtz's own `docs/holtz/SUMMARY.md` is a sahjhan render (`renders.toml`), not a subagent Write.
- 2026-11-17T22:38Z [claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)] Owner ruled 2026-11-17 (session 6c8e018e), verbatim: "have justine rename her file, it's important she writes it not the prime holtz agent." Route: the rename. The orchestrator-writes default in the body is declined. Name: docs/holtz/justine/JUSTINE-SUMMARY.md, which the 2.1.312 probe wrote from a subagent.
