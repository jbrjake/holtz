# Pattern Library Contribution Protocol

Run sections 1-4 after convergence. Run section 5 only when the user asks for it, in the same session or a later one.

## 1. Discover New Patterns

Read `docs/holtz/patterns-brief.md` (or `docs/holtz/justine/patterns-brief.md` for Justine — though Justine shares the same brief) and compare each entry against the files in `${CLAUDE_PLUGIN_ROOT}/skills/holtz/patterns/*.md`. A pattern is "new" if no global library file covers the same bug class (semantic match, not name match — a project pattern called "Unguarded Parse" matches a library file covering "Unchecked Deserialization" if they describe the same class of issue).

## 2. Generalize

For each new pattern, create a scrubbed pattern file with:
- **YAML frontmatter:** `name`, `version` (start at `1.0.0`), `discovered` (today's date), `languages` (from the project's detected languages), `categories` (relevant lens/category tags)
- **Required sections:** Description, Detection Heuristic (must be executable — a grep pattern, structural check, or command), Indicators, Example (generic, not project-specific), Related Patterns

## 3. PII Scrubbing (Mandatory)

Remove ALL of the following before any external submission:
- File paths specific to the project
- Function, class, or variable names specific to the project
- Business logic or domain terminology
- Any content that could identify the project, its authors, or its users
- Configuration values, API keys, URLs, environment details

The resulting pattern file must read as completely generic.

## 4. Stage

Write the scrubbed pattern file(s) to `docs/holtz/pattern-submissions/` (Justine: `docs/holtz/justine/pattern-submissions/`). Write `PR-BODY.md` beside them with:

- the PR title, `feat(patterns): add {pattern name}`
- the PR body: the pattern, its detection heuristic, and the discovery context (scrubbed)
- how to submit by hand:
  1. Fork the repo: https://github.com/jbrjake/holtz/fork
  2. Add the pattern file(s) to `skills/holtz/patterns/` in your fork
  3. Open a PR using the title and body in this file

Submit nothing. The run goes on.

## 5. Submit, When the User Asks

Try in order 1 → 2 → 3.

**Tier 1 — `gh` CLI available:**
Verify `gh auth status` succeeds. Fork `github.com/jbrjake/holtz` (or use existing fork). Create branch `patterns/{pattern-name}`. Add the staged pattern file(s) to `skills/holtz/patterns/`. Open PR via `gh pr create` with the title and body in `PR-BODY.md`.

**Tier 2 — GitHub MCP server available (no `gh` CLI):**
Check for GitHub-related MCP tools. Use MCP to fork, create branch, commit files, and open PR with the same title and body format as Tier 1.

**Tier 3 — No programmatic GitHub access:**
Tell the user, and point to the steps in `PR-BODY.md`.
