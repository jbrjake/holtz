#!/usr/bin/env python3
"""Prove the target's suite is green on *this* working tree — once, not thrice.

The fix loop used to run the target's full test suite three times per finding:
the fix subagent ran it, the orchestrator re-ran it after committing, and the
``fix_commit`` gate ran it again. Only the last was enforced, and the last two
execute on a byte-identical tree (``git commit`` does not touch working-tree
contents). On the eval harness's own numbers that is ~4.7 h of pytest where
~1.5 h was budgeted.

This script splits "run the suite" from "know the suite passed" so the run can
happen once and the gate can be a predicate instead of a second execution.

Two modes, and the split is the whole design:

``--record``
    The **agent** path. Computes a hash of the working tree, runs the suite,
    and — only on green — records a ``suite_green`` event naming that hash.
    No transition is in flight here, so calling the daemon is safe.

``--check``
    The **gate** path. Recomputes the tree hash and asks whether a
    ``suite_green`` already names it. Pure predicate, exit 0/1, and it never
    touches the daemon socket: ``sahjhan query`` opens the ledger file
    directly (see ``src/cli/query.rs`` — it loads config, resolves the ledger,
    and runs SQL; no socket anywhere), so a gate running inside a transition
    cannot re-enter the daemon that is evaluating it.

Both ledger reads go through ``_ledger_query``, so the gate's evidence and the
baseline lookup can never resolve to different ledgers.

**The agent cannot forge a ``suite_green``.** Three independent layers:

1. The event is ``restricted``, so the daemon refuses a bare ``sahjhan event``.
2. This script lives under ``enforcement/`` — a managed path the pre-edit hook
   and ``bash_guard`` refuse to let the agent modify (cf. #71).
3. ``enforcement/trusted-callers.toml`` pins its SHA-256, so a modified copy
   fails peer authentication and the daemon rejects the write.

And it accepts no caller-supplied hash or result: the tree hash is computed
here, the suite is run here, and the event is written only on an observed
exit 0.

``--scope affected`` narrows the run to the tests the impact graph says cover
what changed since the last ``full`` green. It is a **cost** optimisation, not
a second integrity claim: the source-to-test map is agent-authored, so the
guarantee comes from the periodic full run that ``iteration_boundary``
demands. Every uncertainty in the selection widens back to the full suite —
see ``select_affected``.

Known limitation, stated so nobody "fixes" it by accident: the hash covers
tracked and untracked-but-not-ignored file *contents*, not the interpreter or
installed dependencies. Upgrading a dependency without touching a lockfile
leaves a stale ``suite_green`` valid. Lockfiles are tracked, so the ordinary
case is covered; a bare ``pip install -U`` is not.

Usage::

    python3 verify_suite.py --record [--scope full|affected] [--cwd .]
    python3 verify_suite.py --check  [--scope full|affected] [--cwd .]
    python3 verify_suite.py --print-affected [--cwd .]
"""
from __future__ import annotations

import argparse
import configparser
import fnmatch
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Sequence

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _ledger_query import _hooks_dir, query_ledger, sahjhan_target  # noqa: E402
from _recorded_command import (  # noqa: E402
    CWD_HELP,
    INTERPRETERS,
    refuse_cwd_with_record,
)


def _audit_data_dir(cwd: str) -> str:
    """``_common.audit_data_dir``, reached the way ``sahjhan_target`` reaches
    ``resolve_config_dir``: lazily, through ``enforcement/hooks``.

    Imported rather than restated. Two expressions of "where the audit state
    lives" is what left this file reading a worktree's missing marker while
    the socket beside it resolved correctly.
    """
    sys.path.insert(0, _hooks_dir())
    from _common import audit_data_dir  # noqa: PLC0415

    return str(audit_data_dir(cwd))

# The suite command, in one place. `-x --ff` is the fail-fast pair T1 settled
# on: `--lf`/`--last-failed` is banned because it runs *only* the previously
# failing tests, so a gate using it can pass having executed a two-test subset
# — the false-green class of #83. `--no-cov` is likewise not in the default:
# it is a pytest-cov option, and on a target without that plugin pytest exits 4
# on the unrecognized argument, breaking every such target.
#
# This is the only copy in the tree: every suite gate in
# `enforcement/transitions.toml` delegates to `--check`, which reads the ledger
# rather than running pytest. Do not add a second — a gate that invokes pytest
# itself is both a duplicate default and a suite run this design exists to
# remove (asserted by test_suite_gates_delegate_to_verify_suite).
#
# Only the interpreter in front of it varies (`suite_python`), and the tests
# recon recorded as unable to run here are deselected after it
# (`excluded_tests`). No setting can make the suite something other than pytest
# with these flags (D-v).
PYTEST_ARGS = "-m pytest -x --ff --tb=short -q"
DEFAULT_PYTEST = f"python3 {PYTEST_ARGS}"

# In-tree virtualenv directories, in the order they are looked for. A venv is
# the directory holding `pyvenv.cfg`, which uv, virtualenv, venv and in-project
# poetry all write.
VENV_DIRS = (".venv", "venv")

# `suite_green` is spelled out as a string literal in the gate's SQL below, and
# at the write site in `enforcement/hooks/suite_courier.py`, deliberately, and
# must stay that way in both. `enforcement_lint.py` discovers write paths by
# scanning for the event type as a literal argument to `record_authed_event` —
# that scan is what falsifies the `[[producers]]` declaration in events.toml.
# Hoisting the name into a module constant hides the writer from H2/H3, and an
# event whose declared producer cannot be confirmed is exactly the class of
# defect those checks exist to catch.

# `full` ran everything; `affected` ran the impact-graph subset for the files
# that changed. Ordered weakest-first: a `full` run satisfies a request for
# `affected`, never the reverse — narrowing must always be the explicit ask,
# so a missing scope can only ever over-test.
SCOPES: tuple[str, ...] = ("affected", "full")

# Paths holtz itself writes into the target during an audit. None of them can
# affect the target's tests, and every one of them moves while the audit runs —
# so a hash that saw them would be invalidated by holtz's own bookkeeping, and
# a changed-file list that saw them would treat that bookkeeping as a source
# change with no covering test and widen every `affected` run to the full suite.
#
# `docs/holtz/`: STATUS.md and PUNCHLIST.md are rewritten on every fix, and the
# ledger is appended to by every event.
# `.claude/`: `holtz-start` writes settings.local.json here to raise the audit
# boundary, and `holtz-stop` removes it. Whether that file is visible to git at
# all depends on the user's global excludes, which is exactly the kind of thing
# that makes a green reproduce on one machine and not another.
EXCLUDED_PREFIXES = ("docs/holtz/", ".claude/")

# The only map holtz has from a changed source file to the tests that cover it.
# It is agent-authored, which bounds what an `affected` green may claim — see
# `select_affected`.
GRAPH_PATH = os.path.join("docs", "holtz", "impact-graph.json")

# pytest's exit codes for "the narrowed command could not be run", as distinct
# from "the tests ran and something failed": 4 is a usage error (a path that
# does not collect) and 5 is nothing-collected. Either way the narrowed run proved nothing, so
# the answer is to widen to the full suite. Widening can only ever run more
# tests, so it is always the safe direction; recording the narrow result is
# not.
SELECTION_FAILURE_EXITS = (4, 5)

# The line `--record` prints on green and `suite_courier.py` requires before it
# writes anything. Named here, imported there — the two ends of a channel that
# would fail silently if they ever disagreed about the word.
RECORD_MARKER = "SUITE-GREEN:"

_HOW_TO_EXCLUDE = (
    "A test that cannot run here is recorded with `sahjhan event test_excluded` "
    "during recon, or skipped in the project's own files after it."
)

_PASSED_RE = re.compile(r"(\d+) passed")
_TREE_HASH_RE = re.compile(r"^[0-9a-f]{64}$")
_COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")

# pytest's own `python_files` default, for a project that does not set it.
PYTHON_FILES = ["test_*.py", "*_test.py"]

# The one kind of file that needs no covering test: a README reaches no code.
# Other prose may, as a template or a fixture the code loads.
_README_RE = re.compile(r"^\.?readme(\.(md|rst|txt))?$", re.IGNORECASE)

# Where pytest looks for its settings in a directory, first match wins.
PYTEST_CONFIGS = (
    "pytest.toml", ".pytest.toml", "pytest.ini", ".pytest.ini",
    "pyproject.toml", "tox.ini", "setup.cfg",
)


# ── Tree hashing ─────────────────────────────────────────────────────────────


def _git(args: list[str], cwd: str) -> str | None:
    """Run a git command, returning stripped stdout or None on any failure."""
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def repo_root(cwd: str) -> str | None:
    """The git top-level containing ``cwd``, or None if it is not a repo."""
    return _git(["rev-parse", "--show-toplevel"], cwd)


class TreeHashError(RuntimeError):
    """The working tree has no single content, so no honest hash exists.

    Raised rather than papered over with a fallback digest. A made-up hash
    either matches a green that never covered this tree — a false green — or
    blocks with a reason nobody can act on. Both callers turn this into a
    fail-closed message naming the git error.
    """


def _git_or_raise(
    args: list[str],
    cwd: str,
    env: dict[str, str] | None = None,
    ok: tuple[int, ...] = (0,),
) -> str:
    """Run a git command, raising ``TreeHashError`` on an exit outside ``ok``."""
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=120,
            env=env,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise TreeHashError(f"git {' '.join(args)}: {exc}") from exc
    if proc.returncode not in ok:
        raise TreeHashError(
            f"git {' '.join(args)} exited {proc.returncode}: {proc.stderr.strip()}"
        )
    return proc.stdout.strip()


def _exclude_pathspecs(root: str, env: dict[str, str]) -> list[str]:
    """``:(exclude)`` pathspecs for the excluded directories git does not ignore.

    An ignored directory needs no exclude: `git add -A` never reads it. And
    naming one in an exclude fails the add. `exclude_matches_pathspec()` in
    git's dir.c matches exclude items like positive ones, so
    `:(exclude)docs/holtz` reports a target's ignored `docs` as a path the
    command tried to add, and `git add` exits 1. `check-ignore` exits 1 when it
    ignores none of them, which is not an error.
    """
    prefixes = [p.rstrip("/") for p in EXCLUDED_PREFIXES]
    ignored = set(
        _git_or_raise(["check-ignore", "--", *prefixes], root, env, ok=(0, 1)).splitlines()
    )
    return [f":(exclude){p}" for p in prefixes if p not in ignored]


def compute_tree_hash(root: str) -> str:
    """A stable 64-hex digest of the working tree's testable *content*.

    Content and nothing else: the digest is taken over the git tree object
    that the current working tree would produce, so it is invariant under
    every operation that leaves file contents alone — `git add`, `git commit`,
    `git commit --amend`. That invariance is the point. `git commit` does not
    touch a working-tree byte, so a suite proven green before it is still
    green after it, and the fix loop needs one recorded run per fix instead of
    one on each side of the commit.

    Mechanically: copy the real index (which carries git's stat cache, so only
    files whose stat data changed are re-hashed — the reason this stays
    O(changed) rather than O(repo)), stage everything against the copy, drop
    the excluded directories, and ask git for the tree oid. Ignored paths are
    skipped by `git add`'s own gitignore handling, which is what keeps a
    byte-compile or a venv write from invalidating a green suite.

    Two side effects are deliberately suppressed, because `--check` is a
    predicate that runs against someone else's repository:

    * the **index** is a throwaway copy, so staging state is untouched;
    * the **object directory** is redirected at a temp dir with the real store
      as an alternate, so blobs git would otherwise write land somewhere that
      is deleted on the way out. Dedup still works — existing objects are
      found through the alternate and not rewritten.
    """
    index_path = _git_or_raise(["rev-parse", "--git-path", "index"], root)
    if not os.path.isabs(index_path):
        index_path = os.path.join(root, index_path)
    objects_path = _git_or_raise(["rev-parse", "--git-path", "objects"], root)
    if not os.path.isabs(objects_path):
        objects_path = os.path.join(root, objects_path)

    scratch = tempfile.mkdtemp(prefix="holtz-tree-hash-")
    try:
        scratch_index = os.path.join(scratch, "index")
        if os.path.exists(index_path):
            # A fresh index would re-hash every file in the repo; the copy
            # keeps the stat cache, so unchanged files are taken on their
            # recorded oid. On a repo with no index yet there is nothing to
            # copy and nothing to save.
            #
            # `copy2`, not `copyfile`, and the difference is a false green.
            # Git decides an index entry is trustworthy by comparing the
            # file's stat data against the entry's — but a file written in the
            # same clock second as the index cannot be judged that way, since
            # git stores whole seconds. Git's own guard is to distrust any
            # entry whose mtime is not older than *the index file's own
            # mtime*, and re-read the content. `copyfile` stamps the copy with
            # the current time, which makes every entry look safely older than
            # the index and silently disables that guard: a same-second,
            # same-size edit is then read off the stale cached oid, and the
            # hash names a tree that no longer exists. `copy2` preserves the
            # timestamp, so the copy inherits the guard along with the cache.
            shutil.copy2(index_path, scratch_index)
        scratch_objects = os.path.join(scratch, "objects")
        os.makedirs(scratch_objects, exist_ok=True)

        env = dict(os.environ)
        env["GIT_INDEX_FILE"] = scratch_index
        env["GIT_OBJECT_DIRECTORY"] = scratch_objects
        env["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = objects_path

        _git_or_raise(["add", "-A", "--", *_exclude_pathspecs(root, env)], root, env)
        # `add` never introduces an excluded path, but one may already be in
        # the copied index from a previous commit — STATUS.md is committed by
        # the fix loop — and a committed change there would move the tree oid.
        for prefix in EXCLUDED_PREFIXES:
            _git_or_raise(
                ["rm", "--cached", "-r", "-q", "--ignore-unmatch", prefix.rstrip("/")],
                root,
                env,
            )
        tree_oid = _git_or_raise(["write-tree"], root, env)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    if not tree_oid:
        raise TreeHashError("git write-tree produced no tree oid")
    # Digested rather than used raw so the width is fixed at 64 hex whatever
    # the repository's object format is — `suite_green.tree_hash` declares
    # that shape in events.toml, and a sha1 repo's 40-hex oid would not match.
    return hashlib.sha256(f"tree:{tree_oid}".encode()).hexdigest()


# ── Shared helpers ───────────────────────────────────────────────────────────


def _project_anchor(cwd: str) -> str:
    """``_common.project_anchor``, reached lazily like ``_audit_data_dir``."""
    sys.path.insert(0, _hooks_dir())
    from _common import project_anchor  # noqa: PLC0415

    return str(project_anchor(cwd))


def suite_python(root: str, cwd: str) -> str:
    """The interpreter the suite runs under.

    An in-tree virtualenv first — in the tree being tested, then in the main
    checkout, because a fix subagent's linked worktree does not carry the
    gitignored venv. Then ``$HOLTZ_PYTHON``, an interpreter path for an
    environment outside the tree (conda, poetry's cache). Then ``python3``.
    """
    for base in dict.fromkeys((root, _project_anchor(cwd))):
        for name in VENV_DIRS:
            venv = os.path.join(base, name)
            python = os.path.join(venv, "bin", "python")
            if os.path.isfile(os.path.join(venv, "pyvenv.cfg")) and os.path.isfile(python):
                return python
    return os.environ.get("HOLTZ_PYTHON") or "python3"


def excluded_tests(cwd: str) -> tuple[list[str], list[str]]:
    """``(left out, ignored)``: the tests recorded as unable to run here.

    Only what was recorded before the run left recon is left out. A ledger that
    cannot be read leaves out nothing, which can only run more tests.
    """
    binary, config_dir, _problem = sahjhan_target(cwd)
    if binary is None or config_dir is None:
        return [], []
    rows, _problem = query_ledger(
        binary,
        config_dir,
        cwd,
        "SELECT test_id, seq < COALESCE((SELECT MIN(seq) FROM events "
        "WHERE type='state_transition' AND \"to\" <> 'recon'), seq + 1) AS in_recon "
        "FROM events WHERE type='test_excluded' ORDER BY seq",
    )
    kept: dict[bool, dict[str, None]] = {True: {}, False: {}}
    for row in rows or []:
        kept[str(row.get("in_recon")).lower() == "true"][str(row.get("test_id"))] = None
    return list(kept[True]), [t for t in kept[False] if t not in kept[True]]


def suite_command(root: str, cwd: str, excluded: Sequence[str] = ()) -> str:
    """The suite command this run will execute (or did)."""
    return f"{shlex.quote(suite_python(root, cwd))} {PYTEST_ARGS}" + "".join(
        f" --deselect={shlex.quote(test_id)}" for test_id in excluded
    )


def accepted_scopes(requested: str) -> tuple[str, ...]:
    """Scopes that satisfy a request for ``requested``, weakest first.

    ``full`` is accepted everywhere: running more tests than asked can never
    turn a red suite green.
    """
    return SCOPES[SCOPES.index(requested):]


def _run_number(cwd: str) -> str:
    """Current run number from sahjhan's active-ledger marker ('0' if none).

    Read at the project anchor, not at ``cwd``. The marker lives under the
    gitignored audit directory, so a linked worktree does not carry it and a
    cwd-relative read returns ``"0"`` — which ``events.toml`` accepts against
    ``^\\d+$``. Because sahjhan's emit resolver inherits the newest ledger
    value, one such write poisons run attribution for every event after it.
    """
    marker = os.path.join(_audit_data_dir(cwd), "active-ledger")
    try:
        with open(marker, encoding="utf-8") as fh:
            return fh.read().strip().replace("run-", "") or "0"
    except OSError:
        return "0"


def _record_command(scope: str) -> str:
    """The exact command that satisfies a failing ``--check``.

    A block whose printed escape does not run is the #77 deadlock shape, so
    this names the absolute path of the very file being executed.
    """
    return f"python3 {os.path.abspath(__file__)} --record --scope {scope}"


# One recognizer, defined beside the command it recognizes. `suite_courier.py`
# imports it rather than carrying a second regex: the courier records only for
# a command it can identify, so a drift between "what the skill file teaches"
# and "what the courier accepts" would be a silent deadlock — the agent runs a
# green suite and nothing is ever written.
SCRIPT_TAIL = os.path.join("enforcement", "scripts", "verify_suite.py")

#: The invariant head of the taught invocation — what a courier quotes back
#: when it refuses a shape. Pinned against the document by
#: `TestTheWarningQuotesTheTaughtForm` rather than trusted to stay in step.
TAUGHT_PREFIX = (
    "python3 ${CLAUDE_PLUGIN_ROOT}/enforcement/scripts/verify_suite.py --record"
)
_INTERPRETERS = INTERPRETERS


def record_scope_of(segment: str) -> str | None:
    """The scope a shell segment records for, or None if it is not that command.

    Read from the command text *as typed*, which is what the host reports to a
    PostToolUse hook — `${CLAUDE_PLUGIN_ROOT}` is still a literal at that
    point, so the script is identified by its tail rather than by resolving a
    path the hook cannot expand the same way the shell did.

    Scope comes from here rather than from the run's own report on purpose. A
    `--scope affected` run that could not prove a subset widens to the whole
    suite, and recording that as `full` would let an implicit widening satisfy
    the three transitions that demand an explicit full green. The claim the
    command made is the conservative one, and it is the one the host saw.

    `--cwd` is rejected rather than parsed. The courier hashes the tree at the
    *event's* cwd, so a run pointed somewhere else would have this repo's hash
    attached to another repo's result — and the flag exists for tests and
    diagnostics, not for the recorded path.
    """
    try:
        tokens = shlex.split(segment)
    except ValueError:
        return None
    if len(tokens) < 3:
        return None
    if os.path.basename(tokens[0]) not in _INTERPRETERS:
        return None
    if not tokens[1].endswith(SCRIPT_TAIL):
        return None

    scope = "full"  # build_parser's default for --scope
    rest = tokens[2:]
    seen_record = False
    while rest:
        flag = rest.pop(0)
        if flag == "--record":
            seen_record = True
        elif flag == "--scope" and rest and rest[0] in SCOPES:
            scope = rest.pop(0)
        else:
            return None
    return scope if seen_record else None


def _block(reason: str, tree_hash: str, accepted: tuple[str, ...], scope: str) -> int:
    """Report a blocked check: why, on what tree, and what to run.

    Every ``--check`` failure that ``--record`` can clear goes through here,
    including the ones that are really configuration problems. A ledger that
    does not exist yet reads to the engine as an I/O error, but to the agent
    it means exactly what an empty ledger means — no evidence — and it is
    cleared by exactly the same command. Naming the underlying error *and* the
    escape keeps both audiences served: the operator learns the ledger is
    missing, the agent still has a runnable next step.
    """
    print(
        f"FAIL: {reason}\n"
        f"  tree_hash={tree_hash}\n"
        f"  accepted scopes: {', '.join(accepted)}\n"
        f"  Run: {_record_command(scope)}",
        file=sys.stderr,
    )
    return 1


# ── Affected-scope selection ─────────────────────────────────────────────────


def _baseline_commit(cwd: str) -> tuple[str | None, str]:
    """HEAD of the most recent tree proven green at ``full`` scope.

    Basing ``affected`` on the last *full* green, rather than on the last
    green of any scope, is deliberate. Chaining affected runs off each other
    is only sound if the selection is complete, and a hand-authored impact
    graph is not — a source file nobody drew a `tests` edge for would fall out
    of every window forever. Measuring from the last full green instead bounds
    the untested gap to one iteration: `iteration_boundary` demands a full
    run every few fixes, and that re-bases the window.
    """
    binary, config_dir, problem = sahjhan_target(cwd)
    if binary is None or config_dir is None:
        return None, f"cannot reach the ledger — {problem}"

    rows, problem = query_ledger(
        binary,
        config_dir,
        cwd,
        "SELECT commit_hash FROM events WHERE type='suite_green' "
        "AND scope='full' AND commit_hash IS NOT NULL ORDER BY seq DESC LIMIT 1",
    )
    if rows is None:
        return None, problem
    if not rows:
        return None, "no full-scope suite_green to measure changes against"

    commit = str(rows[0].get("commit_hash") or "")
    if not _COMMIT_RE.match(commit):
        return None, f"the last full suite_green names no usable commit ({commit!r})"
    return commit, ""


def _changed_since(root: str, baseline: str) -> tuple[list[str] | None, str]:
    """Paths that differ from ``baseline``, including uncommitted work.

    ``git diff --name-only <commit>`` compares the commit against the
    *working tree*, so one command covers both the commits made since the
    baseline and edits not yet committed. That matters because the fix loop
    records on both sides of a commit: the subagent proves its work before
    committing, the orchestrator proves the committed tree after.
    """
    if _git(["cat-file", "-e", f"{baseline}^{{commit}}"], root) is None:
        return None, f"baseline commit {baseline} is not in this repository"

    diff = _git(["diff", "--name-only", "--no-renames", baseline], root)
    if diff is None:
        return None, f"git could not diff against {baseline}"
    untracked = _git(["ls-files", "--others", "--exclude-standard"], root) or ""

    changed = {
        path
        for path in (diff.splitlines() + untracked.splitlines())
        if path and not path.startswith(EXCLUDED_PREFIXES)
    }
    return sorted(changed), ""


def _pytest_config(path: str) -> dict | None:
    """The pytest settings a file holds, or None if it does not configure pytest."""
    name = os.path.basename(path)
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        if name == "pyproject.toml":
            table = tomllib.loads(text).get("tool", {}).get("pytest")
            return table.get("ini_options", table) if table else None
        if name.endswith(".toml"):
            return tomllib.loads(text).get("pytest", {})
        parser = configparser.ConfigParser(interpolation=None, strict=False)
        parser.read_string(text)
    except (OSError, ValueError, AttributeError, configparser.Error):
        return None
    section = "tool:pytest" if name == "setup.cfg" else "pytest"
    if parser.has_section(section):
        return dict(parser[section])
    return {} if name in ("pytest.ini", ".pytest.ini") else None


def _pytest_settings(root: str, cwd: str) -> dict:
    """The project's pytest settings, found from ``cwd`` up as pytest finds them.

    Read rather than asked of pytest: ``suite_courier.py`` makes the same
    selection outside the sandbox, where no project code may run.
    """
    top, base = os.path.realpath(root), os.path.realpath(cwd)
    while True:
        for name in PYTEST_CONFIGS:
            config = _pytest_config(os.path.join(base, name))
            if config is not None:
                return config
        if base in (top, os.path.dirname(base)):
            return {}
        base = os.path.dirname(base)


def _python_files(settings: dict) -> list[str]:
    value = settings.get("python_files", PYTHON_FILES)
    return shlex.split(value) if isinstance(value, str) else [str(v) for v in value]


def _is_test_file(path: str, patterns: Sequence[str]) -> bool:
    """Whether ``path`` is one of the project's test files, by pytest's own match.

    A pattern has to name tests, with a word in the file's own name. ``*.py``
    and ``tests/*.py`` match source and helpers too. A helper that selected
    itself would run nothing, and the tests that cover it would be left out of
    the green. A file no pattern names needs a ``tests`` edge like any other.
    """
    for pattern in patterns:
        stem = os.path.splitext(os.path.basename(pattern))[0]
        if not re.search(r"[A-Za-z]{3}", re.sub(r"\[.*?\]", "", stem)):
            continue
        if "/" in pattern:
            matched = fnmatch.fnmatch(path, pattern if os.path.isabs(pattern) else f"*/{pattern}")
        else:
            matched = fnmatch.fnmatch(os.path.basename(path), pattern)
        if matched:
            return True
    return False


def _tests_reading(rel: str, root: str, settings: dict) -> tuple[set[str] | None, str]:
    """The test files a changed README could turn red: the ones that name it.

    ``(None, reason)`` when that cannot be told. pytest collects prose when its
    options say so, a ``conftest.py`` can collect it by a glob, and what a helper
    beside the tests reads may reach any of them.
    """
    if re.search(r"doctest-glob|markdown", str(settings.get("addopts", ""))):
        return None, f"{rel} changed, and pytest's options collect prose"
    listed = _git(["ls-files", "-z", "-co", "--exclude-standard"], root)
    if listed is None:
        return None, f"{rel} changed, and git could not list what may read it"
    files = [path for path in listed.split("\0") if path.endswith(".py")]
    patterns = _python_files(settings)
    beside_tests = {
        os.path.dirname(path) for path in files
        if _is_test_file(os.path.join(root, path), patterns)
    }
    names = [os.path.basename(rel)]
    if suffix := os.path.splitext(rel)[1]:
        names.append(f"*{suffix}")
    readers = set()
    for path in files:
        if os.path.dirname(path) not in beside_tests and os.path.basename(path) != "conftest.py":
            continue
        try:
            with open(os.path.join(root, path), "rb") as fh:
                text = fh.read()
        except OSError:
            continue  # listed by git and deleted from the tree
        if not any(name.encode() in text for name in names):
            continue
        if not _is_test_file(os.path.join(root, path), patterns):
            return None, f"{rel} changed, and any test may use {path}, which reads it"
        readers.add(path)
    return readers, ""


def _load_graph(cwd: str) -> tuple[dict, list] | None:
    """Read the impact graph as *data*, or None if it is unusable.

    ``cwd``'s own, else the audited checkout's: a fixer's worktree has no
    ``docs/holtz`` when the project does not track it. ``impact_graph.py``
    looks in the same order, so an edge it adds is an edge this reads.

    Parsed here rather than imported from
    ``skills/holtz/scripts/impact_graph.py`` on purpose. This process is the
    one the daemon authenticates to write a restricted ``suite_green``;
    importing a module from a path the agent can write would let
    agent-authored *code* run under that identity, which is a strictly bigger
    hole than reading agent-authored *data*. What is needed here is a
    one-hop edge lookup, not a copy of ``blast_radius``.
    """
    path = os.path.join(cwd, GRAPH_PATH)
    if not os.path.exists(path):
        path = os.path.join(_project_anchor(cwd), GRAPH_PATH)
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None
    nodes = data.get("nodes") if isinstance(data, dict) else None
    edges = data.get("edges") if isinstance(data, dict) else None
    if not isinstance(nodes, dict) or not isinstance(edges, list):
        return None
    return nodes, edges


def _covering_tests(rel: str, nodes: dict, edges: list) -> set[str]:
    """Files of the test nodes joined to ``rel`` by a ``tests`` edge.

    Direction follows ``references/impact-graph-operations.md``, which teaches
    ``add_edge <test_file_id> <function_id> tests`` — the *source* is the
    test. Reading it the other way round would silently return the wrong set,
    so it is asserted by a test rather than left to the comment.
    """
    covered = {
        nid for nid, node in nodes.items()
        if isinstance(node, dict) and node.get("file") == rel
    }
    if not covered:
        return set()

    sources = {
        edge.get("source") for edge in edges
        if isinstance(edge, dict)
        and edge.get("type") == "tests"
        and edge.get("target") in covered
    }
    files = set()
    for source in sources:
        node = nodes.get(source)
        if isinstance(node, dict) and node.get("file"):
            files.add(node["file"])
    return files


def select_affected(root: str, cwd: str) -> tuple[list[str] | None, str]:
    """Test files covering everything changed since the last full green.

    Returns ``(files, "")`` when the subset can be trusted, or
    ``(None, reason)`` when it cannot — and *every* uncertainty returns None.
    Narrowing is earned per changed file: one file the graph cannot account
    for widens the whole run back to the full suite. That is #83's lesson
    stated positively — a selective suite that quietly skips the file you just
    changed is a green that means nothing.

    What an ``affected`` green does and does not claim: the source-to-test map
    is ``docs/holtz/impact-graph.json``, which the agent writes. So this is a
    **cost** optimisation bounded by the periodic full run that
    ``iteration_boundary`` requires, not an independent integrity claim. A
    bogus ``tests`` edge can narrow one ``fix_commit``; it cannot survive the
    next boundary, which accepts ``full`` and nothing else.
    """
    baseline, reason = _baseline_commit(cwd)
    if baseline is None:
        return None, reason

    changed, reason = _changed_since(root, baseline)
    if changed is None:
        return None, reason
    if not changed:
        return None, f"nothing has changed since {baseline[:7]}"

    # Loaded on first need, not up front: a change that is only test files
    # answers itself, and a project that has not been mapped yet should not be
    # denied that. Once a source file needs the map, an unreadable one widens.
    graph: tuple[dict, list] | None = None
    settings = _pytest_settings(root, cwd)
    patterns = _python_files(settings)

    selected: set[str] = set()
    for rel in changed:
        if os.path.basename(rel) == "conftest.py":
            # A conftest reshapes collection and fixtures for every test
            # beneath it. No `tests` edge expresses that, and no selection
            # short of the full suite is honest about it.
            return None, f"{rel} changed — a conftest's reach is every test below it"
        if _is_test_file(os.path.join(root, rel), patterns):
            selected.add(rel)
            continue
        if graph is None:
            graph = _load_graph(cwd)
            if graph is None:
                return None, f"no readable impact graph at {GRAPH_PATH}"
        nodes, edges = graph
        covering = _covering_tests(rel, nodes, edges)
        if not covering and _README_RE.match(os.path.basename(rel)):
            readers, reason = _tests_reading(rel, root, settings)
            if readers is None:
                return None, reason
            selected |= readers
            continue
        if not covering:
            return None, (
                f"no `tests` edge covers {rel} — add one with "
                "`impact_graph.py add_edge <test_file_id> <entity_id> tests`"
            )
        selected |= covering

    if not selected:
        return None, "only a README changed, and that selects no test"
    present = sorted(
        path for path in selected if os.path.isfile(os.path.join(root, path))
    )
    if not present:
        return None, "every selected test file is missing from the working tree"
    return present, ""


def _suite_invocation(
    cwd: str, root: str, scope: str, excluded: Sequence[str] = (),
) -> tuple[str, str]:
    """The command to run and the scope it will actually prove.

    The returned scope is what gets recorded, so it is always what ran: a
    request for ``affected`` that could not be narrowed comes back as
    ``full``. Recording the request rather than the result would understate a
    full run, and ``full`` satisfies an ``affected`` check anyway.
    """
    base = suite_command(root, cwd, excluded)
    if scope != "affected":
        return base, "full"

    files, reason = select_affected(root, cwd)
    if files is None:
        print(f"verify_suite: running the full suite — {reason}", file=sys.stderr)
        return base, "full"

    print(
        f"verify_suite: affected subset, {len(files)} file(s): {' '.join(files)}",
        file=sys.stderr,
    )
    return base + " " + " ".join(shlex.quote(path) for path in files), "affected"


# ── Modes ────────────────────────────────────────────────────────────────────


def _suite_env() -> dict[str, str]:
    return {name: value for name, value in os.environ.items() if name != "PYTEST_ADDOPTS"}


def _swallowed_tests(python: str, excluded: Sequence[str], cwd: str) -> list[str]:
    """The tests ``--deselect`` drops that nobody recorded.

    pytest reads a deselected id as a prefix, so leaving out ``test_pool``
    leaves out ``test_pool_size`` too. ``test_pool[1]`` is the same test.
    """
    open_ids = [test_id for test_id in excluded if not test_id.endswith("]")]
    named = dict.fromkeys(test_id.split("::", 1)[0] for test_id in open_ids)
    files = [path for path in named if os.path.isfile(os.path.join(cwd, path))]
    if not files:
        return []
    # `--verbosity=-1` prints one id a line whatever `-q` or `-v` the project's
    # own `addopts` carries.
    listed = subprocess.run(
        [python, "-m", "pytest", "--collect-only", "--verbosity=-1", *files],
        cwd=cwd, env=_suite_env(), capture_output=True, text=True,
    ).stdout.splitlines()

    def recorded(line: str) -> bool:
        return any(line == t or line.startswith((f"{t}[", f"{t}::")) for t in excluded)

    return [line for line in listed if line.startswith(tuple(open_ids)) and not recorded(line)]


def _run_suite(command: str, cwd: str) -> subprocess.CompletedProcess:
    """Run the suite command. Print its output when it fails, its last line when not.

    An agent pipes a green run's pages of progress into `tail`, and a piped run
    is not recorded.
    """
    print(f"verify_suite: running {command}", file=sys.stderr)
    proc = subprocess.run(
        command, shell=True, cwd=cwd, env=_suite_env(), capture_output=True, text=True,
    )
    if proc.returncode:
        sys.stdout.write(proc.stdout)
        sys.stderr.write(proc.stderr)
    elif lines := proc.stdout.strip().splitlines():
        print(lines[-1])
    return proc


def mode_record(cwd: str, root: str, scope: str) -> int:
    """Run the suite and, on green, emit the evidence a courier hook records.

    This runs inside the sandbox — it is the agent's own shell — so it cannot
    reach the daemon socket and cannot write the restricted ``suite_green``
    event itself. It does the one thing only a process in the project can do:
    run the tests. ``suite_courier.py``, which Claude Code fires outside the
    sandbox, turns that into a ledger entry.

    The split is not just plumbing, it is better provenance. Everything a gate
    reads is now derived by the courier from git and from the command text the
    host reports, rather than computed by a process the agent controls. What
    crosses this boundary — the marker below — carries only the fields no gate
    consults.
    """
    tree_hash = compute_tree_hash(root)
    print(f"verify_suite: tree_hash={tree_hash}", file=sys.stderr)
    if os.environ.get("HOLTZ_PYTEST"):
        print(
            "verify_suite: $HOLTZ_PYTEST is ignored — the suite is always "
            "`<python> -m pytest`. Set $HOLTZ_PYTHON to an interpreter path "
            "for an environment outside the tree.",
            file=sys.stderr,
        )
    if os.environ.get("PYTEST_ADDOPTS"):
        print(
            "verify_suite: $PYTEST_ADDOPTS is ignored — the suite runs as the "
            f"project's own files configure it. {_HOW_TO_EXCLUDE}",
            file=sys.stderr,
        )
    excluded, late = excluded_tests(cwd)
    for test_id in excluded:
        print(f"verify_suite: not run, as recon recorded: {test_id}", file=sys.stderr)
    for test_id in late:
        print(
            f"verify_suite: recorded after recon and ignored: {test_id}. {_HOW_TO_EXCLUDE}",
            file=sys.stderr,
        )

    python = suite_python(root, cwd)
    command, scope = _suite_invocation(cwd, root, scope, excluded)
    proc = _run_suite(command, cwd)

    if scope == "affected" and proc.returncode in SELECTION_FAILURE_EXITS:
        # The narrowed command did not run tests and fail — it failed to run
        # tests. A usage error or an empty collection says the selection is
        # unusable here, not that the code is broken, and the honest response
        # to "I could not test the subset" is to test everything.
        print(
            f"verify_suite: the affected subset proved nothing "
            f"(exit {proc.returncode}) — widening to the full suite",
            file=sys.stderr,
        )
        command, scope = suite_command(root, cwd, excluded), "full"
        proc = _run_suite(command, cwd)

    passed = _PASSED_RE.search(proc.stdout)
    if proc.returncode == 0 and (swallowed := _swallowed_tests(python, excluded, cwd)):
        proc = _run_suite(
            " ".join([suite_command(root, cwd), *map(shlex.quote, swallowed)]), cwd,
        )

    if proc.returncode != 0:
        print(
            f"FAIL: suite exited {proc.returncode} — nothing recorded. "
            "Fix the failures and run this again."
            + (
                "\n  If the failure is the subset itself rather than the code, "
                f"--scope full always satisfies a --scope {scope} check."
                if scope == "affected"
                else ""
            ),
            file=sys.stderr,
        )
        return proc.returncode

    evidence = {"command": command, "scope_ran": scope, "python": python}
    if passed:
        evidence["test_count"] = passed.group(1)

    # Printed last so it survives output truncation, and only on green — the
    # courier requires it, which is what keeps "the host fired PostToolUse"
    # from being the sole thing standing between a red suite and a recorded
    # green. Claude Code 2.x omits `exit_code` from the event and fires
    # PostToolUse only on success, so on its own that signal has no second
    # opinion; this is the second opinion.
    print(
        f"PASS: suite green scope={scope} tree_hash={tree_hash} — not recorded yet; "
        "`suite_green recorded` follows when it is"
    )
    print(f"{RECORD_MARKER} {json.dumps(evidence, sort_keys=True)}")
    return 0


def mode_check(cwd: str, root: str, scope: str) -> int:
    """Exit 0 iff a ``suite_green`` already covers this exact tree."""
    tree_hash = compute_tree_hash(root)
    accepted = accepted_scopes(scope)
    scope_list = ", ".join(f"'{s}'" for s in accepted)
    # The scopes come from a fixed tuple and the hash is computed here, never
    # supplied by a caller — but assert the hex shape anyway before it reaches
    # a SQL string. The property that makes the interpolation safe should be
    # checked at the point that relies on it, not just argued for in a comment.
    if not _TREE_HASH_RE.match(tree_hash):  # pragma: no cover - unreachable
        print(f"FAIL: computed tree hash is malformed: {tree_hash!r}", file=sys.stderr)
        return 1
    sql = (
        "SELECT count(*) AS n FROM events WHERE type='suite_green' "
        f"AND tree_hash='{tree_hash}' AND scope IN ({scope_list})"
    )

    binary, config_dir, problem = sahjhan_target(cwd)
    # Fail closed, and *without* an escape line. An unevaluable suite gate that
    # allowed the transition would be a silent false green — the thing this
    # whole mechanism exists to prevent — so a broken toolchain blocks and says
    # which part broke. It does not print `Run: … --record`, because with no
    # sahjhan binary that command cannot work either; an escape that does not
    # run is the #77 deadlock shape.
    if binary is None or config_dir is None:
        print(f"FAIL: cannot evaluate the suite gate — {problem}", file=sys.stderr)
        return 1

    rows, problem = query_ledger(binary, config_dir, cwd, sql)
    if rows is None:
        return _block(problem, tree_hash, accepted, scope)

    try:
        count = int(rows[0]["n"])
    except (IndexError, KeyError, TypeError, ValueError) as exc:
        return _block(
            f"cannot read the ledger query result: {exc}", tree_hash, accepted, scope
        )

    if count > 0:
        print(f"PASS: suite_green recorded for tree_hash={tree_hash} (scope in {accepted})")
        return 0

    return _block(
        "no suite_green for this working tree", tree_hash, accepted, scope
    )


# ── Entrypoint ───────────────────────────────────────────────────────────────


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Record or check that the suite passed on this working tree"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--record",
        action="store_true",
        help="run the suite and record suite_green on success (agent path)",
    )
    group.add_argument(
        "--check",
        action="store_true",
        help="exit 0 iff suite_green already covers this tree (gate path)",
    )
    group.add_argument(
        "--print-tree-hash",
        action="store_true",
        help="print the computed tree hash and exit (diagnostic)",
    )
    group.add_argument(
        "--print-affected",
        action="store_true",
        help=(
            "print the test files --scope affected would run, one per line, "
            "and why it would not narrow (diagnostic; empty means full suite)"
        ),
    )
    parser.add_argument(
        "--scope",
        choices=SCOPES,
        default="full",
        help=(
            "which slice of the suite: 'full' runs everything (default); "
            "'affected' runs the tests covering what changed since the last "
            "full green, and widens back to 'full' whenever it cannot prove "
            "that subset is complete"
        ),
    )
    parser.add_argument("--cwd", default=None, help=CWD_HELP)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    refuse_cwd_with_record(parser, args)
    cwd = os.path.abspath(args.cwd or ".")

    root = repo_root(cwd)
    if root is None:
        print(
            f"FAIL: {cwd} is not inside a git repository — the tree hash "
            "cannot be computed, so the suite result cannot be pinned to a tree.",
            file=sys.stderr,
        )
        return 1

    if args.print_affected:
        files, reason = select_affected(root, cwd)
        if files is None:
            print(f"verify_suite: would run the full suite — {reason}", file=sys.stderr)
            return 0
        print("\n".join(files))
        return 0

    # Every remaining mode hashes the tree first, and a tree git cannot stage
    # has no honest hash. Fail closed here rather than in three places, and
    # *without* an escape line: `--record` would hit the identical error, so
    # printing it as the next step would be the #77 shape — a block whose only
    # stated remedy cannot run. The remedy is whatever git's message names.
    try:
        if args.print_tree_hash:
            print(compute_tree_hash(root))
            return 0
        if args.record:
            return mode_record(cwd, root, args.scope)
        return mode_check(cwd, root, args.scope)
    except TreeHashError as exc:
        print(
            f"FAIL: cannot hash the working tree — {exc}\n"
            "  No suite can be proven against a tree git cannot stage. Fix what "
            "git reports above, then run this again.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
