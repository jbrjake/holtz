# Merge Protocol

This file defines the merge classification rules and protocol for Adversarial Self-Play — the mode where Holtz and Justine audit the same codebase in parallel and their findings are merged into a unified punchlist. The parent process orchestrates the merge after both auditors reach convergence (or one stalls).

> **Note:** This protocol is consumed by the merge-agent (Sonnet model) during automated merges, and by Holtz directly when reviewing merge output. See [merge-examples.md](merge-examples.md) for a worked example of each class.

## Overview

Adversarial Self-Play dispatches both auditors simultaneously against the same codebase. Each auditor works independently through their full audit methodology — Holtz with depth-first analysis, Justine with breadth-first analysis. Neither auditor sees the other's findings during the audit.

After both auditors reach convergence (or one stalls), the parent process merges their punchlists into a unified result. `merge_punchlists.py` applies the classification rules below. The merge agent decides two things the script cannot: which findings at the same place are the same bug, and which contradiction candidates hold. Contradictions are flagged for human review. The merge checks no finding against the code. Afterwards Holtz checks only the contradictions and the pairs graded differently ([phase-merge.md](phase-merge.md), item 4).

**Inputs:**
- Holtz's findings — on the ledger. `python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/findings.py list --all`.
- `docs/holtz/justine/PUNCHLIST.md` — the only copy of Justine's findings; she keeps no ledger.

**Outputs:**
- Justine's unmatched findings, recorded as `finding` events. `docs/holtz/PUNCHLIST.md` is then the unified worklist.
- `docs/holtz/MERGE-REPORT.md` — statistics, blind spot analysis, flagged items.

## Stall Conditions

An auditor is considered **stalled** if either condition is met:

1. **Inactivity:** Its `STATUS.md` has not been updated in more than 30 minutes.
2. **No progress:** It has completed 3 consecutive fix loop iterations with no reduction in open punchlist items.

If one auditor stalls, the parent proceeds with the merge using whatever findings the stalled auditor produced up to that point. The merge report notes which auditor stalled, at what step, and how many findings it produced before stalling.

## Merge Classification Rules

Classify each item in either punchlist by the table below. Process all items from both punchlists — do not skip any.

| Classification | Condition | Action |
|----------------|-----------|--------|
| **Agreement** | Same bug found by both auditors | Nothing to record. List the pair in the report. |
| **Holtz-only** | Found by Holtz, not by Justine | Nothing to record. |
| **Justine-only** | Found by Justine, not by Holtz | One `sahjhan event finding`, keeping her `BJ-NNN` id. |
| **Severity disagreement** | Same bug found by both, different severity | If Justine's is higher, re-file Holtz's id at her severity. List in the report. |
| **Reachability disagreement** | Same bug found by both, different reachability | If Justine's is more reachable, re-file Holtz's id at her reachability. If Holtz's is already deferred, record hers under her `BJ-NNN` id instead, and both stay. List in the report. |
| **Contradictory** | One auditor says X is a bug, the other explicitly verified X as correct | Record per its class, and flag: `**Contradictory:** Holtz says {X}, Justine says {Y}`. Do not auto-resolve. |

From most to least reachable: `user_reachable`, `fault_injected`, `theoretical`.

Keep ids as filed. Re-filing an existing id supersedes it: the punchlist keeps the last filing per id.

Every recorded finding carries the `**Lens:**` its punchlist item states, so a merged finding is gated by that lens's completion check like any other.

**Note:** Severity disagreement is a sub-case of Agreement — both auditors found the same bug, they just disagree on severity. In the merge report, severity disagreements are counted in the Agreement section total (e.g., "5 items found by both auditors, including 2 with severity disagreements") and listed individually in the Severity Disagreements section for visibility. They are NOT double-counted in the merged total. A reachability disagreement is counted the same way, unless hers was recorded as her own finding: that pair is one Holtz-only and one Justine-only.

Contradictions stay OPEN. Do not run a deferral transition on one.

### Same Place

Two findings are at the **same place** when both name one file and, for any place the first names and any place the second names, at least one of these holds:

- Their lines or ranges overlap, or are **within 5 of each other** (inclusive).
- They name the same function or class, exactly.
- One names lines, the other a function or class, and the lines fall within its body.
- Neither names a line, a function or a class.

Category plays no part.

### Same Bug

Two findings at the same place are the **same bug** when fixing Holtz's finding as he wrote it also fixes Justine's. Read both descriptions.

| Pair | Same bug? |
|------|-----------|
| One defect, described twice, under any two categories | Yes |
| A defect, and the missing or weak test that lets it through | Yes |
| Holtz's finding lists several defects and Justine's is one he lists | Yes |
| Justine's finding names a defect Holtz's does not, or another file that has the same defect | No |
| Two different wrong behaviors of one function, line or test | No |

When unsure, answer no.

One of Justine's findings can be the same bug as one of Holtz's, not two. Several of hers can be the same bug as one of his.

## Running the Merge

1. List the pairs at the same place:

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/enforcement/scripts/merge_punchlists.py" \
     --justine docs/holtz/justine/PUNCHLIST.md --pairs
   ```

   It writes `docs/holtz/justine/SAME-PLACE.md`: each Holtz finding, then the Justine findings at its place. Nothing is recorded.

2. Read all of `SAME-PLACE.md` and decide which pairs are the same bug.

3. Merge, naming those pairs, or `--same none` if there are none:

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/enforcement/scripts/merge_punchlists.py" \
     --justine docs/holtz/justine/PUNCHLIST.md --same BH-006:BJ-063 BH-004:BJ-001
   ```

   A named pair is an Agreement, and a Severity or Reachability disagreement if those grades differ. Every other finding is Holtz-only or Justine-only. It records them, and writes the report and the merged impact graph. Add `--dry-run` to write the report without touching the ledger.

   It refuses a name that `SAME-PLACE.md` does not list, and records nothing. Correct the name and run it again.

4. Adjudicate the contradiction candidates it prints to stderr: a finding whose text calls a defect the other auditor filed correct behavior. Each is already recorded under its own class. Read both findings, decide, and rewrite the report's `## Contradictions` section with the ones that hold.

## Output File

### Merge Report: `docs/holtz/MERGE-REPORT.md`

The merge's only file. `merge_complete` gates on it existing with all four sections non-empty.

````markdown
# Adversarial Self-Play Merge Report

**Date:** {ISO date}
**Holtz findings:** {N total items from Holtz's punchlist}
**Justine findings:** {N total items from Justine's punchlist}
**Merged total:** {N items in unified punchlist}

## Agreement
{N} items found by both auditors
{N} other pairs at the same place kept as two findings each

{List each agreed item with its merged ID and original IDs}

## Holtz-only
{N} items — suggests depth-first analysis found subtle bugs

{List each Holtz-only item with its merged ID and original ID}

## Justine-only
{N} items — suggests breadth-first analysis found surface bugs

{List each Justine-only item with its merged ID and original ID}

## Severity Disagreements
{N} items — listed with both ratings

{For each:}
- **BH-{NNN}:** Holtz={severity}, Justine={severity}. Using {higher severity}.

## Reachability Disagreements
{N} items — listed with both grades

{For each, one of:}
- **BH-{NNN}:** Holtz={reachability}, Justine={reachability}. Using {the more reachable}.
- **BH-{NNN}:** Holtz={reachability}, Justine={reachability}. BH-{NNN} is closed, so BJ-{NNN} is filed as its own finding.

## Contradictions
{N} items — flagged for human review

{For each:}
- **BH-{NNN}:** Holtz says {X}. Justine says {Y}.

## Blind Spot Analysis
Based on what each auditor missed:
- **Holtz's blind spots:** {pattern in Justine-only findings — e.g., "missed 3 surface-level doc/drift items in README paths"}
- **Justine's blind spots:** {pattern in Holtz-only findings — e.g., "missed 2 deep bug/state issues requiring multi-step data flow analysis"}
````

## Post-Merge Fix Ownership

**Holtz owns the merged punchlist and runs the fix loop.** Justine's role ends at convergence of her audit — she finds bugs, she does not fix them.

Post-merge sequence:

1. Holtz's worklist is `docs/holtz/PUNCHLIST.md`.
2. Holtz runs Steps 10-16 (fix loop, pattern analysis, convergence, resweep) on the merged items.
3. Parent process archives `docs/holtz/justine/` to `docs/holtz/archive/justine-{ISO date}/`, then deletes the archived `impact-graph.json` (its data has already been merged into the canonical graph — the archive retains all other files for reference).
4. Justine is not re-dispatched for the fix loop.
5. If a full re-audit is needed after fixes, a new adversarial self-play round can be initiated.

## Impact Graph Merge

`merge_punchlists.py` folds Justine's impact graph (`docs/holtz/justine/impact-graph.json`) into the canonical graph (`docs/holtz/impact-graph.json`) by these rules:

| Conflict | Resolution |
|----------|-----------|
| **Same node updated by both** | Merge `audit_count` by summing both values. Use the most recent `last_audited` timestamp. |
| **Same edge added by both with different metadata** | Keep the edge with the more recent timestamp. Append the other auditor's `note` to the metadata. |
| **Different edges between same nodes** | Keep both edges. Different relationship types or observations are distinct data. |
| **Node exists in one graph only** | Add it to the canonical graph unchanged. |
| **Edge exists in one graph only** | Add it to the canonical graph unchanged. |

After the merge, delete `docs/holtz/justine/impact-graph.json` — the canonical graph is the single source of truth.

## Worked Examples

See [merge-examples.md](merge-examples.md) for a worked example of each class, and of two different bugs at the same place.

## Rules

- **Every finding from both auditors ends up on the ledger.**
- **Never auto-resolve a contradiction.** Flag in the report, leave OPEN.
- **Higher severity wins, and so does the more reachable grade.** Re-file Holtz's id at them.
- **Use Holtz's description for agreements.** If Justine observed something he did not, re-file his id with it appended.
- **Never renumber.**
- **Do not merge patterns here.** Note any Justine pattern in the report; it enters `docs/holtz/patterns-brief.md` at the next pattern round.
