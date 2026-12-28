# Punchlist Format

## Item Template

````markdown
### BH-{NNN}: {title}
**Severity:** CRITICAL | HIGH | MEDIUM | LOW
**Reachability:** user_reachable | fault_injected | theoretical ← required
**Category:** {from taxonomy below}
**Location:** `path/to/file.py:NN`
**Status:** OPEN | IN PROGRESS | RESOLVED | DEFERRED
**Pattern:** {PAT-NNN if applicable}
**Determinism:** {deterministic | intermittent | theoretical} ← bug/* categories only, optional for others
**Investigation:** {`docs/holtz/investigations/BH-{NNN}.md` if complex, omit if straightforward}
**Lens:** {which analytical lens discovered this finding — one of the 13 names `python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/parse_lens_registry.py --names-only` prints, required}

**Problem:** {What's wrong. Actual vs expected behavior. 1-3 sentences.}

**Evidence:** {How found. Code snippet, doc quote, or grep result.}

**Discovery Chain:** {observation} → {inference} → {conclusion}

**Acceptance Criteria:**
- [ ] {Testable condition that must be true when fixed}
- [ ] {Validation: the test that proves it}

**Validation Command:**
```bash
{exact command to verify}
```

**Resolution:** {After fix: commit hash, test name, brief description}
**Root Cause Confidence:** {LOW/MEDIUM/HIGH — for items that went through investigation}
````

## Severities
- **CRITICAL:** Data loss, security vuln, crash in production path. Fix immediately.
- **HIGH:** Incorrect documented behavior, test hiding bugs. This cycle.
- **MEDIUM:** Edge case failures, missing tests, doc drift. Next cycle.
- **LOW:** Code quality, minor inconsistencies. As time permits.

## Reachability

Assess for every finding. `sahjhan event finding` requires
`--field reachability=<value>`.

- **user_reachable** — some input, call, or document a user controls reaches it
- **fault_injected** — reachable only by making another call raise
- **theoretical** — no path found; reachability itself is unestablished

A `theoretical` finding is deferred automatically when it is filed, and appears
in `docs/holtz/DEFERRED.md` with reason `theoretical`. Grade at filing time: the
id stays deferred once it is. If a probe later establishes a path, file the
defect as a new finding at `user_reachable`.

## Caused by a fix

When a fix this run committed introduced the defect, end the `description` with
`caused by <hash>`, naming that commit. Find it with
`git blame -L <line>,<line> -- <file>`. Do not write `caused by` for a commit that
only touched the code or exposed the defect.

## Categories
`bug/logic` `bug/state` `bug/error-handling` `bug/security` `bug/type`
`test/missing` `test/bogus` `test/mock-abuse` `test/fragile` `test/shallow` `test/integration-gap`
`doc/drift` `doc/missing`
`design/coupling` `design/duplication` `design/dead-code` `design/inconsistency`

## Determinism Values

For `bug/*` categories, assess determinism during Step 8 (adversarial code audit):

- **deterministic** — reliably triggered by a specific input or sequence
- **intermittent** — occurs under some conditions but not all (timing, load, ordering)
- **theoretical** — identified from code analysis, not yet observed in practice (race conditions, uncovered paths)

This informs the reproduction strategy in Step 10. Deterministic bugs get a standard reproduction test. Intermittent bugs get statistical reproduction (loop test N times). Theoretical bugs may require the can't-reproduce protocol.

## Discovery Chain

A required field on every punchlist item, positioned between **Evidence** and **Acceptance Criteria**. It captures the auditor's reasoning from observation to conclusion as a sequence of short statements connected by `→`.

**Format:** 1-4 steps, each step one clause, connected by `→`.

```markdown
**Discovery Chain:** `_section_from_original` calls `re.search` on `original_block`
→ `original_block` contains code fences with bold text
→ `section_re` stops at bold text
→ section content silently truncated
```

Discovery Chain is required for all items regardless of status (OPEN, RESOLVED, DEFERRED). It documents how the finding was discovered, which does not change after resolution.

## Pattern Block
```markdown
## Pattern: PAT-{NNN}: {name}
**Instances:** BH-003, BH-007, BH-012
**Root Cause:** {Why this class exists}
**Systemic Fix:** {What prevents the entire class}
**Detection Rule:** {grep/lint rule for future instances}
```

## File Structure
```markdown
# Holtz Punchlist
> Generated: {date} | Project: {name} | Baseline: {N pass, M fail, K skip}

## Summary
| Severity | Open | Resolved | Deferred |
|----------|------|----------|----------|

## Patterns
{pattern blocks}

## Items
{items ordered by severity then ID}
```

## Rules
- Resolved items stay (audit trail). Update status + fill Resolution field.
- After status change: update summary table counts and pattern block if applicable.
- Evidence is recommended but not enforced — the validator warns on missing Evidence but does not error. Include it whenever possible.
- Determinism, Investigation, and Root Cause Confidence fields are optional. Only add them when relevant.
- Lens is required on every item and must name one of the 13 lenses. The validator errors on an item that omits it or states a name outside the set.
- Items deferred due to can't-reproduce must include evidence of reproduction attempts in the Evidence section or the linked investigation file.
