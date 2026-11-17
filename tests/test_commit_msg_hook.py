"""Tests for the post-commit git hook: version bumping and the README badges."""

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from git_env import scrubbed_env  # noqa: E402

HOOK_PATH = Path(__file__).parent.parent / "git-hooks" / "post-commit"


def _env() -> dict[str, str]:
    """`scrubbed_env()` without the suite's own coverage settings either.

    Under `--cov`, conftest exports `COVERAGE_FILE` and `COVERAGE_PROCESS_START`
    at this repo's database. Left in place, the fixture's `coverage run` and
    the tmp repo's post-commit both use holtz's `.coverage` instead of their own.
    """
    return {k: v for k, v in scrubbed_env().items() if not k.startswith(("COVERAGE_", "COV_CORE_"))}


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, env=_env()
    )


def _setup_git_repo(tmp_path: Path, version: str = "0.4.0") -> Path:
    """Create a minimal git repo with plugin.json and the commit-msg hook installed."""
    subprocess.run(["git", "init", str(tmp_path)], check=True, capture_output=True, env=_env())
    _git(tmp_path, "config", "user.email", "test@test.com")
    _git(tmp_path, "config", "user.name", "Test")

    # Create plugin.json
    plugin_dir = tmp_path / ".claude-plugin"
    plugin_dir.mkdir()
    plugin_json = plugin_dir / "plugin.json"
    plugin_json.write_text(json.dumps({"name": "test", "version": version}, indent=2) + "\n")

    # Install our hook
    hooks_dir = tmp_path / ".git" / "hooks"
    hooks_dir.mkdir(exist_ok=True)
    hook_dest = hooks_dir / "post-commit"
    hook_dest.symlink_to(HOOK_PATH.resolve())

    # Initial commit (without hook — use a no-bump prefix)
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "chore: initial commit")

    return tmp_path


def _make_commit(repo: Path, msg: str, touch_file: str = "dummy.txt", body: str = "") -> subprocess.CompletedProcess:
    """Create a file and commit with the given message. Returns the completed process."""
    dummy = repo / touch_file
    dummy.write_text(msg)
    _git(repo, "add", touch_file)
    cmd = ["git", "-C", str(repo), "commit", "-m", msg]
    if body:
        cmd.extend(["-m", body])
    return subprocess.run(cmd, capture_output=True, text=True, env=_env())


def _get_version(repo: Path) -> str:
    """Read the current version from plugin.json."""
    plugin_json = repo / ".claude-plugin" / "plugin.json"
    return json.loads(plugin_json.read_text())["version"]


class TestMinorBump:
    def test_feat_bumps_minor(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.4.0")
        result = _make_commit(repo, "feat: add new feature", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "0.5.0"

    def test_feat_with_scope_bumps_minor(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.4.0")
        result = _make_commit(repo, "feat(auth): add login", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "0.5.0"


class TestPatchBump:
    def test_fix_bumps_patch(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.5.0")
        result = _make_commit(repo, "fix: resolve crash", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "0.5.1"

    def test_perf_bumps_patch(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.5.0")
        result = _make_commit(repo, "perf: optimize query", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "0.5.1"

    def test_fix_with_scope_bumps_patch(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "1.2.3")
        result = _make_commit(repo, "fix(parser): handle edge case", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "1.2.4"


class TestMajorBump:
    def test_feat_bang_bumps_major(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "1.2.3")
        result = _make_commit(repo, "feat!: redesign API", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "2.0.0"

    def test_fix_bang_bumps_major(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "1.2.3")
        result = _make_commit(repo, "fix!: breaking change in error format", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "2.0.0"

    def test_breaking_change_in_body_bumps_major(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "1.2.3")
        result = _make_commit(repo, "feat: add new API", "a.txt", body="BREAKING CHANGE: removes old endpoint")
        assert result.returncode == 0
        assert _get_version(repo) == "2.0.0"


class TestNoBump:
    def test_docs_no_bump(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.4.0")
        result = _make_commit(repo, "docs: update README", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "0.4.0"

    def test_chore_no_bump(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.4.0")
        result = _make_commit(repo, "chore: clean up deps", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "0.4.0"

    def test_refactor_no_bump(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.4.0")
        result = _make_commit(repo, "refactor: simplify logic", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "0.4.0"

    def test_test_no_bump(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.4.0")
        result = _make_commit(repo, "test: add coverage", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "0.4.0"

    def test_ci_no_bump(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.4.0")
        result = _make_commit(repo, "ci: update workflow", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "0.4.0"

    def test_style_no_bump(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.4.0")
        result = _make_commit(repo, "style: format code", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "0.4.0"

    def test_merge_commit_no_bump(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.4.0")
        result = _make_commit(repo, "Merge branch 'feature/foo' into dev", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "0.4.0"

    def test_non_conventional_no_bump(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.4.0")
        result = _make_commit(repo, "random commit message", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "0.4.0"


class TestCumulativeBumping:
    def test_feat_then_fix_then_feat(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.4.0")
        _make_commit(repo, "feat: first feature", "a.txt")
        assert _get_version(repo) == "0.5.0"
        _make_commit(repo, "fix: a fix", "b.txt")
        assert _get_version(repo) == "0.5.1"
        _make_commit(repo, "feat: second feature", "c.txt")
        assert _get_version(repo) == "0.6.0"


class TestGuards:
    def test_bumps_from_disk_version_when_plugin_json_modified(self, tmp_path: Path) -> None:
        repo = _setup_git_repo(tmp_path, "0.4.0")
        # Modify plugin.json without staging it — post-commit reads the disk version
        plugin_json = repo / ".claude-plugin" / "plugin.json"
        data = json.loads(plugin_json.read_text())
        data["version"] = "1.0.0"
        plugin_json.write_text(json.dumps(data, indent=2) + "\n")
        # post-commit reads 1.0.0 from disk and bumps to 1.1.0 (feat → minor)
        # Note: the old commit-msg hook had an "already modified" guard that
        # skipped bumping. post-commit hooks run after the commit is created
        # and always bump from the disk version.
        result = _make_commit(repo, "feat: bumps from disk version", "a.txt")
        assert result.returncode == 0
        assert _get_version(repo) == "1.1.0"


_README = (
    "![3 tests](https://img.shields.io/badge/tests-3_total-brightgreen.svg)\n"
    "![90% coverage](https://img.shields.io/badge/coverage-90%25-brightgreen.svg)\n"
)

# Four statements, three run by _RUNNER: a fresh database reports 75%.
_MODULE = "def a():\n    return 1\n\n\ndef b():\n    return 2\n"
_RUNNER = "import sys\nsys.path.insert(0, 'src')\nimport mod\nmod.a()\n"


def _coverage_repo(tmp_path: Path, pyproject: str = '[tool.coverage.report]\ninclude = ["src/*"]\n') -> Path:
    """A repo whose `.coverage` measured `src/mod.py` at 75%, every source file older than it.

    The hook reads coverage with `.venv/bin/python` when that exists, and the
    system python3 has no coverage, so the repo's `.venv/bin/python` execs this
    interpreter.
    """
    repo = _setup_git_repo(tmp_path)
    (repo / "README.md").write_text(_README)
    (repo / "pyproject.toml").write_text(pyproject)
    (repo / "src").mkdir()
    (repo / "src" / "mod.py").write_text(_MODULE)
    (repo / "run.py").write_text(_RUNNER)
    venv_python = repo / ".venv" / "bin" / "python"
    venv_python.parent.mkdir(parents=True)
    venv_python.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
    venv_python.chmod(0o755)
    _git(repo, "add", "README.md", "pyproject.toml", "src/mod.py", "run.py")
    _git(repo, "commit", "-m", "chore: add the measured module")
    subprocess.run(
        [sys.executable, "-m", "coverage", "run", "run.py"],
        cwd=repo, check=True, capture_output=True, env=_env(),
    )
    measured = (repo / ".coverage").stat().st_mtime
    os.utime(repo / "src" / "mod.py", (measured - 100, measured - 100))
    return repo


def _committed_readme(repo: Path) -> str:
    return _git(repo, "show", "HEAD:README.md").stdout


class TestCoverageBadge:
    """The coverage badge moves only on a `.coverage` that measured the tree being committed.

    coverage.py maps a database's line numbers onto whatever source is on disk,
    so a database older than the source reports statements added since as missed.
    """

    def test_fresh_database_moves_the_coverage_badge(self, tmp_path: Path) -> None:
        repo = _coverage_repo(tmp_path)
        result = _make_commit(repo, "chore: unrelated", "a.txt")
        assert result.returncode == 0, result.stderr
        assert "coverage-75%25" in _committed_readme(repo)

    def test_source_edited_after_the_run_leaves_the_coverage_badge(self, tmp_path: Path) -> None:
        repo = _coverage_repo(tmp_path)
        measured = (repo / ".coverage").stat().st_mtime
        os.utime(repo / "src" / "mod.py", (measured + 100, measured + 100))
        result = _make_commit(repo, "chore: unrelated", "a.txt")
        assert result.returncode == 0, result.stderr
        assert "coverage-90%25" in _committed_readme(repo)
        assert "src/mod.py" in result.stderr

    def test_without_include_a_non_python_edit_moves_the_coverage_badge(self, tmp_path: Path) -> None:
        # The report then covers run.py too: seven of eight statements, which
        # its TOTAL line rounds to 88%.
        repo = _coverage_repo(tmp_path, pyproject="")
        result = _make_commit(repo, "chore: unrelated", "a.txt")
        assert result.returncode == 0, result.stderr
        assert "coverage-88%25" in _committed_readme(repo)

    def test_a_fractional_total_rounds_as_the_report_does(self, tmp_path: Path) -> None:
        """ho-t7ez9z9. With `precision = 2` the TOTAL line reads 87.50%, and the
        badge rounds it to 88% as the report at precision 0 does."""
        repo = _coverage_repo(tmp_path, pyproject="[tool.coverage.report]\nprecision = 2\n")
        result = _make_commit(repo, "chore: unrelated", "a.txt")
        assert result.returncode == 0, result.stderr
        assert "coverage-88%25" in _committed_readme(repo)

    def test_without_include_any_tracked_source_edit_leaves_the_coverage_badge(self, tmp_path: Path) -> None:
        repo = _coverage_repo(tmp_path, pyproject="")
        measured = (repo / ".coverage").stat().st_mtime
        os.utime(repo / "src" / "mod.py", (measured + 100, measured + 100))
        result = _make_commit(repo, "chore: unrelated", "a.txt")
        assert result.returncode == 0, result.stderr
        assert "coverage-90%25" in _committed_readme(repo)
        assert "src/mod.py" in result.stderr

    def test_source_file_added_after_the_run_leaves_the_coverage_badge(self, tmp_path: Path) -> None:
        # The database never saw src/new.py, so its report omits it entirely.
        repo = _coverage_repo(tmp_path)
        (repo / "src" / "new.py").write_text("def c():\n    return 3\n")
        _git(repo, "add", "src/new.py")
        result = subprocess.run(
            ["git", "-C", str(repo), "commit", "-m", "chore: add a module"],
            capture_output=True, text=True, env=_env(),
        )
        assert result.returncode == 0, result.stderr
        assert "coverage-90%25" in _committed_readme(repo)
        assert "src/new.py" in result.stderr
