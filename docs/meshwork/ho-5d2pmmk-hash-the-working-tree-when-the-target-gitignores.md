---
id: ho-5d2pmmk
title: Hash the working tree when the target gitignores docs/ or .claude/
category: fixes
parent: ho-c3wabwr
seq: 55
verify: contains tests/test_verify_suite.py /def test_[a-z0-9_]*target_ignores_docs/
docs:
  - docs/ARCHITECTURE.md#suite-evidence
relates: [ho-nkq5p22]
status: open
created: 2026-12-08T19:18Z
---
`compute_tree_hash` (`enforcement/scripts/verify_suite.py:304`) runs
`git add -A -- :(exclude)docs/holtz :(exclude).claude` against a copied
index. When the target's `.gitignore` ignores `docs/` or `.claude/`, git
exits 1 with "The following paths are ignored by one of your .gitignore
files", and the hash raises `TreeHashError`. Every `--check`, every `--record`
(`verify_suite.py:702`, `:761`) and the courier's own hash
(`suite_courier.py:324`) go through it, so in such a target no `suite_green`
can be recorded and no gate that reads one can pass: `fix_commit`,
`iteration_boundary`, `set complete perspective`, `converge`.

Cause, in git's `dir.c` (master): `exclude_matches_pathspec()` (line 2282)
decides whether an ignored path is collected for that report. It walks every
pathspec item without skipping the `PATHSPEC_EXCLUDE` magic, so the exclude
item `docs/holtz` matches the ignored `docs`, and `.claude` matches an ignored
`.claude`. This does not depend on the git version.

tqdm ignores `/docs/` (`.gitignore:25`). Session aba867d6, 18:54:05Z, gate
stderr: `FAIL: cannot hash the working tree — git add -A -- :(exclude)docs/holtz
:(exclude).claude exited 1: The following paths are ignored by one of your
.gitignore files: docs`.

Reproduced, git 2.54.0, scratch repos with `docs/holtz/` and `.claude/`
present: exit 1 with `/docs/` ignored, with `.claude/` ignored, and with both.
Exit 0 with neither, and with only `.claude/settings.local.json` ignored.
`--ignore-errors`, `:(exclude,glob)<dir>/**`, and `.` plus the excludes all
still exit 1. Plain `git add -A` with no pathspec exits 0 in every case.

Two shapes exit 0 in those repos: no pathspec at all, leaving the
`git rm --cached` loop that follows to drop the prefixes; or an exclude only
for a prefix `git check-ignore -q` reports as not ignored (it answered
correctly for both `docs/holtz` and `.claude`). The first stages `.claude/`
and `docs/holtz/` into the throwaway index on every hash, agent worktrees
under `.claude/` included. Ask before choosing if the code does not settle it.

Also: `main()` (`verify_suite.py:888-891`) appends "A tree with unmerged
paths has no single content to prove a suite against. Resolve the conflict"
to every `TreeHashError`. tqdm had no conflict; the hint points the wrong way.

Done when `tests/test_verify_suite.py` holds a test whose name carries
`target_ignores_docs` that hashes a repo whose `.gitignore` ignores `/docs/`
and `.claude/` while `docs/holtz/` and `.claude/` exist, gets a hash, and
finds it unmoved by a change under either directory.

## log
- 2026-12-08T19:18Z created
