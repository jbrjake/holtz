"""The fix loop's taught sequence, executed rather than described.

`phase-fix-loop.md` now tells each fix subagent to commit in its own worktree,
rebase onto the orchestrator's branch, and only then record `suite_green`; the
orchestrator fast-forwards. The whole design rests on one identity: **the tree
the subagent proved is byte-for-byte the tree that lands on the branch.** If it
does not hold, `fix_commit`'s suite gate recomputes a hash no green names and
the loop rejects every good fix — which is what shipped in v0.141.2 from a
different cause, with a green gate the whole time.

A line-order test (`test_subagent_contract_consistency.py`) checks that the
steps are *taught* in the right order. This one runs them, with real git and
the real `compute_tree_hash`, because the ordering rule and the identity it
buys are different claims.
"""
from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import textwrap

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(REPO_ROOT, "enforcement", "scripts")


def _load_verify_suite():
    path = os.path.join(SCRIPTS_DIR, "verify_suite.py")
    spec = importlib.util.spec_from_file_location("_verify_suite_wtm", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_verify_suite = _load_verify_suite()
compute_tree_hash = _verify_suite.compute_tree_hash


def _clean_env() -> dict[str, str]:
    """See test_worktree_boundary._clean_env — pre-commit exports GIT_DIR."""
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def _git(*args: str, cwd: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=cwd, check=check, capture_output=True, text=True, env=_clean_env(),
    )


def _write(path: str, name: str, body: str) -> None:
    with open(os.path.join(path, name), "w", encoding="utf-8") as fh:
        fh.write(body)


@pytest.fixture
def project(tmp_path):
    """A repo on `main` with two source files, and a worktree factory."""
    root = str(tmp_path / "project")
    os.makedirs(root)
    _git("init", "-q", "-b", "main", cwd=root)
    _git("config", "user.email", "t@example.com", cwd=root)
    _git("config", "user.name", "T", cwd=root)
    _write(root, "alpha.py", "def a():\n    return 1\n")
    _write(root, "beta.py", "def b():\n    return 2\n")
    _git("add", "-A", cwd=root)
    _git("commit", "-qm", "init", cwd=root)

    def worktree(name: str) -> str:
        path = str(tmp_path / "project" / ".claude" / "worktrees" / name)
        _git("worktree", "add", "-q", "-b", f"fix/{name}", path, "main", cwd=root)
        return path

    return {"root": root, "worktree": worktree}


PHASE_FIX_LOOP = os.path.join(
    REPO_ROOT, "skills", "holtz", "references", "phase-fix-loop.md"
)


def _taught_start() -> tuple[int, str]:
    """Where Step A's step 0 begins in the file, and the commands it teaches."""
    with open(PHASE_FIX_LOOP, encoding="utf-8") as fh:
        text = fh.read()
    step = re.search(r"^0\. [^\n]*\n\s+```bash\n(.*?)^\s+```", text, re.M | re.S)
    assert step, "phase-fix-loop.md teaches a fixer no step 0"
    return step.start(), textwrap.dedent(step.group(1)).replace("<branch>", "audited")


def _run_taught(commands: str, cwd: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", "-c", commands],
        cwd=cwd, capture_output=True, text=True, env=_clean_env(),
    )


@pytest.fixture
def cut_from(project):
    """A worktree cut from ``base`` while the checkout audits another branch.

    Claude Code cuts one from ``origin/<default-branch>`` unless
    ``worktree.baseRef`` is ``head``, and then from the checkout's own HEAD.
    """
    root = project["root"]
    _git("branch", "audited", cwd=root)
    _write(root, "alpha.py", "def a():\n    return 'fixed on main'\n")
    _write(root, "only_on_main.py", "")
    _git("add", "-A", cwd=root)
    _git("commit", "-qm", "main moves on", cwd=root)
    _git("switch", "-q", "audited", cwd=root)
    _write(root, "beta.py", "def b():\n    return 'audited'\n")
    _git("commit", "-qam", "the branch under audit", cwd=root)

    def cut(base: str) -> str:
        path = os.path.join(root, ".claude", "worktrees", f"from-{base}")
        _git("worktree", "add", "-q", "-b", f"fix/from-{base}", path, base, cwd=root)
        return path

    return cut


@pytest.mark.parametrize("base", ["main", "audited"])
def test_a_fixer_starts_from_the_audited_branch(project, cut_from, base):
    """The taught start puts the worktree on the audited code, whatever cut it."""
    wt = cut_from(base)

    started = _run_taught(_taught_start()[1], wt)

    assert started.returncode == 0, started.stderr
    assert compute_tree_hash(wt) == compute_tree_hash(project["root"])
    assert _git("rev-parse", "HEAD", cwd=wt).stdout == _git(
        "rev-parse", "audited", cwd=wt
    ).stdout


def test_the_taught_check_fails_where_the_start_did_not_take(cut_from):
    """The last line alone reports a worktree that holds other code, and names it."""
    check = _taught_start()[1].strip().splitlines()[-1]

    wrong = _run_taught(check, cut_from("main"))

    assert wrong.returncode != 0
    assert "alpha.py" in wrong.stdout


def test_the_taught_start_keeps_uncommitted_work(project, cut_from):
    """Run by mistake in the audited checkout, it discards nothing."""
    root = project["root"]
    _write(root, "alpha.py", "work in progress\n")

    _run_taught(_taught_start()[1], root)

    with open(os.path.join(root, "alpha.py"), encoding="utf-8") as fh:
        assert fh.read() == "work in progress\n"


def test_the_start_is_taught_before_anything_else_a_fixer_does():
    """A fixer that reads first has read the wrong branch's code."""
    at, _commands = _taught_start()
    with open(PHASE_FIX_LOOP, encoding="utf-8") as fh:
        text = fh.read()
    sequence = text.index("The subagent runs the enforced TDD sequence itself")
    first = text.index("event fix_start", sequence)

    assert sequence < at < first
    assert "1. " not in text[sequence:at], "a numbered step comes before step 0"
    assert "Before you read any code" in text[at:first]


def _subagent_turn(wt: str, filename: str, body: str, branch: str = "main") -> str:
    """Steps 9 and 10 as the skill file teaches them, returning the proved hash."""
    _write(wt, filename, body)
    _git("add", "-A", cwd=wt)
    _git("commit", "-qm", "fix(x): BH-101", cwd=wt)
    _git("rebase", branch, cwd=wt)
    # The record step hashes the tree at this point; the suite run itself is
    # not what this test is about.
    return compute_tree_hash(wt)


def test_the_tree_the_subagent_proved_is_the_tree_that_lands(project):
    """One subagent, the base case for the identity everything else rests on."""
    root, wt = project["root"], project["worktree"]("fix-a")

    proved = _subagent_turn(wt, "alpha.py", "def a():\n    return 11\n")
    _git("merge", "--ff-only", "fix/fix-a", cwd=root)

    assert compute_tree_hash(root) == proved


def test_a_second_subagent_rebasing_onto_the_first_still_lands_its_own_tree(project):
    """Two subagents, merged serially — the case one-at-a-time existed to avoid.

    B's worktree was created from the base commit, so by the time B finishes,
    the branch has moved under it. Rebasing is what makes B's proved tree equal
    the tree the branch will hold after B merges; without it B's green would
    describe a tree that never existed on the branch.
    """
    root = project["root"]
    a, b = project["worktree"]("fix-a"), project["worktree"]("fix-b")

    proved_a = _subagent_turn(a, "alpha.py", "def a():\n    return 11\n")
    _git("merge", "--ff-only", "fix/fix-a", cwd=root)
    assert compute_tree_hash(root) == proved_a

    # B rebases *after* A has landed, which is the serialized part of the loop.
    proved_b = _subagent_turn(b, "beta.py", "def b():\n    return 22\n")
    _git("merge", "--ff-only", "fix/fix-b", cwd=root)

    assert compute_tree_hash(root) == proved_b
    # And A's work survived: the identity is about content, so a tree that
    # dropped alpha.py's fix would also satisfy the equality above.
    with open(os.path.join(root, "alpha.py"), encoding="utf-8") as fh:
        assert "return 11" in fh.read()


def test_an_unrebased_branch_is_refused_rather_than_merged(project):
    """The doc says a refusal means the rebase is stale. It has to actually refuse.

    A plain `git merge` here would succeed by writing a merge commit, whose
    tree is neither subagent's — so the fast-forward restriction is what turns
    a silent wrong answer into a visible one.
    """
    root = project["root"]
    a, b = project["worktree"]("fix-a"), project["worktree"]("fix-b")

    _subagent_turn(a, "alpha.py", "def a():\n    return 11\n")
    _git("merge", "--ff-only", "fix/fix-a", cwd=root)

    # B commits but never rebases, so its branch no longer descends from main.
    _write(b, "beta.py", "def b():\n    return 22\n")
    _git("add", "-A", cwd=b)
    _git("commit", "-qm", "fix(x): BH-102", cwd=b)

    refused = _git("merge", "--ff-only", "fix/fix-b", cwd=root, check=False)

    assert refused.returncode != 0, refused.stdout
    assert compute_tree_hash(root) == compute_tree_hash(a), (
        "a refused merge must leave the branch exactly where it was"
    )


def _refused_after_a_lands(project) -> tuple[str, str, str]:
    """B rebases and records while A is still out; A lands; B is refused.

    Returns (root, B's worktree, the hash B's first green names).
    """
    root = project["root"]
    a, b = project["worktree"]("fix-a"), project["worktree"]("fix-b")
    _subagent_turn(a, "alpha.py", "def a():\n    return 11\n")
    stale = _subagent_turn(b, "beta.py", "def b():\n    return 22\n")
    _git("merge", "--ff-only", "fix/fix-a", cwd=root)
    refused = _git("merge", "--ff-only", "fix/fix-b", cwd=root, check=False)
    assert refused.returncode != 0, "B was rebased onto a branch A has since moved"
    return root, b, stale


def test_a_refused_subagent_is_reworked_rebase_then_record(project):
    """W30 / item 23, V2: the rework path step 11 teaches, run.

    Sent back, B rebases onto the branch as it stands now and records again.
    The second green names the tree that lands, so step 11 accepts it, and B
    still has one commit.
    """
    root, b, stale = _refused_after_a_lands(project)

    _git("rebase", "main", cwd=b)
    reworked = compute_tree_hash(b)
    _git("merge", "--ff-only", "fix/fix-b", cwd=root)

    assert compute_tree_hash(root) == reworked
    assert reworked != stale, "the first green must not already name the landed tree"
    log = _git("log", "--oneline", "fix/fix-a..fix/fix-b", cwd=root).stdout
    assert len(log.strip().splitlines()) == 1, log


def test_a_rework_that_skips_the_record_lands_a_tree_no_green_names(project):
    """W30 / item 23, V3: rebasing again without recording again stays detectable.

    The merge succeeds, and the only green B holds names the tree from before
    its second rebase — so step 11's `--check` finds none for the landed tree.
    What it prints for that is pinned in `test_subagent_contract_consistency`.
    """
    root, b, stale = _refused_after_a_lands(project)

    _git("rebase", "main", cwd=b)
    _git("merge", "--ff-only", "fix/fix-b", cwd=root)

    assert compute_tree_hash(root) != stale


def test_a_conflicting_rebase_aborts_without_a_second_commit(project):
    """The stated way out when two fixes touch the same lines.

    A subagent gets one commit — the pending-commit block is keyed on the
    actor and its escape belongs to the orchestrator — so the conflict path
    has to end in `--abort` and a report, never in committing again.
    """
    root = project["root"]
    a, b = project["worktree"]("fix-a"), project["worktree"]("fix-b")

    _subagent_turn(a, "alpha.py", "def a():\n    return 11\n")
    _git("merge", "--ff-only", "fix/fix-a", cwd=root)

    _write(b, "alpha.py", "def a():\n    return 99\n")
    _git("add", "-A", cwd=b)
    _git("commit", "-qm", "fix(x): BH-102", cwd=b)
    conflicted = _git("rebase", "main", cwd=b, check=False)
    assert conflicted.returncode != 0, "expected a conflict on the same lines"

    _git("rebase", "--abort", cwd=b)

    # One commit on B's branch, and the worktree is usable again.
    log = _git("log", "--oneline", "main..fix/fix-b", cwd=root).stdout
    assert len(log.strip().splitlines()) == 1, log
    assert _git("status", "--porcelain", cwd=b).stdout.strip() == "", (
        "an aborted rebase must leave the worktree clean enough to report from"
    )
