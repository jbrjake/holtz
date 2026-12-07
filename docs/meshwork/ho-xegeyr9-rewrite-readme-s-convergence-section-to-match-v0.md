---
id: ho-xegeyr9
title: Rewrite README's Convergence section to match v0.170.15
category: rulings
labels: [owner-call]
seq: 100
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w28--items-12--16-readme-contradiction-then-the-changelog
status: blocked
created: 2026-10-20T19:35Z
verify: contains docs/meshwork/ho-xegeyr9-rewrite-readme-s-convergence-section-to-match-v0.md /^- 2026-\d\d-\d\d owner confirmed/
handoff: |
  The README is committed at 049cf0f: the owner's revised text, plus
  docs/diagrams/holtz-convergence.{dot,svg}. This task closes only on the
  owner's own dated "owner confirmed" line in this file. Do not write it
  for
  the owner.
  
  Open in the committed text, flagged to the owner and not changed: the
  MEDIUM row says "half of mediums have to be fixed". `converge` has no
  MEDIUM conjunct (dropped in ca29f69); `medium_deferral_budget` only caps
  deferrals at half.
  
  The sentence "If that turns anything up, it's back to the fix loop"
  depends on ho-341g7s6.
blocked-reason: README committed at 049cf0f; waiting on the owner's dated 'owner confirmed' line
---
README's Convergence section contradicts the release: it says "max 15 fix
commits enforced by the Sahjhan gate" (`README.md:138`), and the README's
description of convergence says "until two consecutive passes find nothing
new" (`README.md:9`, `:26`; `:38` has "two consecutive passes produce zero new
findings"). The release left it unchanged because the README's voice is Jon's.
W28 (item 12) removed the README's other contradictions.

Closes on a dated line the owner appends to this file.

## log
- 2026-10-20T19:35Z created
- 2026-12-07T15:38Z open→doing — claimed by claude (70c8df64-fab8-497f-8e96-89ece8a45fba)
- 2026-12-07T15:45Z handoff by claude (70c8df64-fab8-497f-8e96-89ece8a45fba)
- 2026-12-07T15:45Z doing→blocked — Waiting on the owner's review of the uncommitted README draft (2026-12-07)
- 2026-12-07T17:22Z handoff by claude (70c8df64-fab8-497f-8e96-89ece8a45fba)
- 2026-12-07T17:22Z blocked→open
- 2026-12-07T17:22Z open→blocked — README committed at 049cf0f; waiting on the owner's dated 'owner confirmed' line

## comments
- 2026-12-07T15:45Z [claude (70c8df64-fab8-497f-8e96-89ece8a45fba)] Drafted 2026-12-07 and left UNCOMMITTED for the owner, per the owner's instruction this session: "DO NOT COMMIT the changes to the README.md. leave them uncommitted, for me to review and revise."
  
  Uncommitted in the working tree:
  - `README.md`: line 9 (tagline), line 26, line 38, and the Convergence section's first paragraph, which is now four paragraphs. Justine's paragraph, her diagram and the resume diagram are unchanged.
  - `docs/diagrams/holtz-convergence.dot`, redrawn, and `docs/diagrams/holtz-convergence.svg`, re-rendered from it. The diagram is in the Convergence section and taught the old rule ("zero OPEN items AND no new items (2 iters)", "3 consecutive LOW"). The committed SVG came from graphviz 14.1.4 and this one from 16.1.0, so the whole file diffs.
  
  Checked against the tree at 0bca42e (v0.170.15 and HEAD do not differ here: `git diff v0.170.15..HEAD` touches neither transitions.toml nor protocol.toml, and only post_tool_hook's recording in hooks.toml):
  - `converge`: `enforcement/transitions.toml:573-611`. Lens completion: `:514-546`. The 15-per-window cap: `:165`. `iteration_boundary`: `:307-369`. `pattern_done`: `:438-469`.
  - Queries in `enforcement/protocol.toml`: `amplification_diverging`, `medium_deferral_budget`, `round_item_cap_exceeded`, `pattern_analysis_overdue` (two dry rounds, the round-8 stale-sweep swap, the >25 suspension), `all_critical_resolved`, `open_theoretical_findings` (every severity).
  - Edit warning at 8: `enforcement/hooks.toml`. Stall: `_protocol_cache.py:1082` (`stall > 15` blocks non-sahjhan Bash) and `protocol_tracker.py:555-560` (sleep counts 2; reads, tests and lint count 0; a commit clears it). SAME_ITEM: `phase-fix-loop.md:250`, which is advisory.
  - tqdm figures: `docs/case-studies/2026-08-18-tqdm-process-postmortem.md`, §1 (124 → 273, 2.43 per close, every critical closed on day one, 0 deferred) and `:145-146` (133 of 273 batch-deferrable in about 5 agent-minutes).
  - All five README tests in `tests/test_integration.py` pass on the draft (`5 passed`). The README has no test that reads the convergence prose itself.
  
  Left as they were, for the owner to decide: line 26's "fixes them with TDD", which reads as every defect although MEDIUM/LOW can be deferred, and Justine's "single-pass" paragraph, which still matches her J5.
  
  Filed from this session: ho-hf99yex (the same stale diagram inside `phase-fix-loop.md`), ho-341g7s6, ho-8ycw2ke (two `converge` comments describe conjuncts that are gone), ho-pzd5q77 (`iteration_complete` is never taught). **ho-341g7s6 affects this draft.** The draft puts the final sweep before `converge`, which is how the state machine is built: `final_sweep` → `sweep_dirty`. `phase-convergence.md` teaches Step 16's resweep after `confirm_convergence`, in `converged`, which has no path back to `fix_loop`. Whichever way ho-341g7s6 goes, the README's "If it finds something, the loop goes back" should match it.
- 2026-12-07T16:53Z [claude (70c8df64-fab8-497f-8e96-89ece8a45fba)] Second pass, 2026-12-07, still UNCOMMITTED. The owner revised lines 9, 26 and 38 and asked for the Convergence block in the owner's voice, modelled on the sahjhan, meshwork and float-abel READMEs. The block is now: a plain definition, a table of what each kind of finding has to be before the run ends, how the loop gets there, a 'Why not just fix everything?' subsection on tqdm, a circuit-breaker table, and a limits paragraph (the three-attempt rule is only an instruction; severity and reachability are Holtz's call at filing). New tqdm claims come from the post-mortem: §2 (all 20 criticals fixed on day one), §3.1 (46% of findings generated in the fix loop, 133 of them in pattern-analysis windows, 41 of 56 day-7–8 resolutions were the loop's own findings) and §3.4 (133 of 273 batch-deferrable; deferral unblocked; the persona and red flags pushed against it). Not used: the post-mortem's quote of SKILL.md:37 as 'Work every finding.', because the line goes on 'resolving or deferring each per the deferral rules'. The five README tests pass on the draft.
- 2026-12-07T17:22Z [claude (70c8df64-fab8-497f-8e96-89ece8a45fba)] Committed at 049cf0f, on the owner's instruction this session: "ok i'm good with it after heavy revision. you can commit the readme change". The commit holds the owner's revised README and the redrawn holtz-convergence diagram. Flagged to the owner and left as written: the MEDIUM row's "half of mediums have to be fixed" (no gate requires it). The five README tests pass at 049cf0f.
