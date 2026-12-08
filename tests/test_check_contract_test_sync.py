"""scripts/check_contract_test_sync.sh: skill edits need contract tests or [skip-contract].

ho-8xy0qsd. The scan for [skip-contract] piped the commit log into
``grep -q`` under ``set -o pipefail``. grep exits at the first match; on a log
larger than the pipe buffer echo is still writing, gets EPIPE, and the
pipeline reports echo's failure, so a tagged PR failed the check.
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from git_env import scrubbed_env  # noqa: E402

SCRIPT = Path(__file__).parent.parent / "scripts" / "check_contract_test_sync.sh"

#: Well past a 64 KB pipe buffer, so grep matches and exits while echo writes.
_LONG_BODY = "A line of a long commit message, as this repo writes them.\n" * 2000


def _env() -> dict[str, str]:
    """No pull_request variables: the script reads the tag from HEAD's log."""
    env = scrubbed_env(GITHUB_BASE_REF="main")
    env.pop("GITHUB_HEAD_REF", None)
    return env


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=_env())


def _repo_with_a_skill_edit(tmp_path: Path, message: str) -> Path:
    """origin/main has a skill file; HEAD changes it, committed with ``message``."""
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True, env=_env())
    _git(repo, "config", "user.email", "test@test.com")
    _git(repo, "config", "user.name", "Test")
    skill = repo / "skills" / "holtz" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("one\n")
    _git(repo, "add", "skills/holtz/SKILL.md")
    _git(repo, "commit", "-q", "-m", "base")
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    skill.write_text("two\n")
    subprocess.run(
        ["git", "-C", str(repo), "commit", "-q", "-a", "-F", "-"],
        input=message, text=True, check=True, capture_output=True, env=_env(),
    )
    return repo


def _check(repo: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", str(SCRIPT)], cwd=repo, capture_output=True, text=True, env=_env(),
    )


class TestSkipContractTag:
    def test_a_tag_atop_a_log_larger_than_the_pipe_buffer_is_found(self, tmp_path: Path) -> None:
        repo = _repo_with_a_skill_edit(tmp_path, "fix: edit a skill [skip-contract]\n\n" + _LONG_BODY)
        result = _check(repo)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "OK: Contract test sync check passed." in result.stdout

    def test_a_tag_in_a_short_log_is_found(self, tmp_path: Path) -> None:
        repo = _repo_with_a_skill_edit(tmp_path, "fix: edit a skill [skip-contract]\n")
        result = _check(repo)
        assert result.returncode == 0, result.stdout + result.stderr

    def test_a_skill_edit_without_the_tag_fails(self, tmp_path: Path) -> None:
        repo = _repo_with_a_skill_edit(tmp_path, "fix: edit a skill\n\n" + _LONG_BODY)
        result = _check(repo)
        assert result.returncode == 1
        assert "skills/holtz/SKILL.md" in result.stdout
