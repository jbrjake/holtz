"""#71: the TDD gate must cover ordinary-source writes via Bash.

The enforcement's TDD "failing test before you touch source" gate was enforced
only against the Write/Edit tools. Bash is an unguarded write primitive:
``cat > src/foo.py`` heredocs, ``tee``, and ``sed -i`` wrote source with no
failing test recorded, bypassing the whole contract (the forensic log in #71).

Two halves are tested here:

  * The *parser* (``_bash_write_targets``, over ``_shell_norm``'s segments and
    words) — it must find real write targets while NOT over-blocking quoted or
    heredoc *data*
    (the false-positive class #71 itself documents: an issue-body heredoc that
    merely quotes ``x > y`` or ``sahjhan pause`` must not be read as a command).
  * The *gate* — a bash write to in-repo source in fix_loop is routed through
    the same ``sahjhan hook eval`` TDD gate as Write/Edit, while docs/out-of-repo
    writes stay exempt and non-writes never reach the eval.
"""
from __future__ import annotations

import os
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENFORCEMENT_HOOKS_DIR = os.path.join(REPO_ROOT, "enforcement", "hooks")
sys.path.insert(0, ENFORCEMENT_HOOKS_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "tests"))

from _sahjhan_bootstrap import _bash_write_targets  # noqa: E402
from _shell_norm import shell_segments  # noqa: E402
from test_sahjhan_integration import (  # noqa: E402
    _create_mock_binary,
    _mock_env,
    assert_allowed,
    assert_blocked,
    run_enforcement_hook,
)

# ---------------------------------------------------------------------------
# Parser: heredoc bodies are not command lines
# ---------------------------------------------------------------------------


def _command_lines(cmd: str) -> list[str]:
    return shell_segments(cmd, resolve=False, heredoc_bodies=False)


class TestHeredocBodiesAreNotCommandLines:
    """The write scan reads ``_shell_norm``'s segments with the bodies left out."""

    def test_body_and_terminator_dropped(self):
        cmd = "cat > f.py <<'EOF'\nimport os\nx > y\nEOF\necho done"
        assert _command_lines(cmd) == ["cat > f.py <<'EOF'", "echo done"]

    def test_unquoted_and_dash_delimiters(self):
        cmd = "cat <<-END\n\tinert\n\tEND\ncat <<END2\ndata\nEND2"
        assert _command_lines(cmd) == ["cat <<-END", "cat <<END2"]

    def test_no_heredoc_leaves_every_segment(self):
        cmd = "echo hi > f.py && grep x g.py"
        assert _command_lines(cmd) == ["echo hi > f.py", "grep x g.py"]

    def test_a_here_string_opens_no_body(self):
        """``<<<`` is a here-string. Read as ``<<``, its word would be a
        delimiter that never arrives, and every later line a body."""
        assert _bash_write_targets("cat <<<EOF\nsed -i 's/a/b/' src/x.py") == ["src/x.py"]


# ---------------------------------------------------------------------------
# Parser: write-target extraction — MUST detect
# ---------------------------------------------------------------------------


class TestWriteTargetsDetected:
    @pytest.mark.parametrize("cmd,expected", [
        ("cat > src/foo.py", "src/foo.py"),
        ("cat >> src/foo.py", "src/foo.py"),
        ("printf 'x' > foo.py", "foo.py"),
        ("echo hi >foo.py", "foo.py"),                       # no space after >
        ("cat > 'my file.py'", "my file.py"),                # quoted target
        ("python gen.py > out.py", "out.py"),
        ("cat x | tee foo.py", "foo.py"),
        ("cat x | tee -a foo.py", "foo.py"),
        ("sed -i 's/a/b/' foo.py", "foo.py"),
        ("sed -i.bak 's/a/b/' foo.py", "foo.py"),
    ])
    def test_detected(self, cmd, expected):
        assert expected in _bash_write_targets(cmd), \
            f"{cmd!r} should yield write target {expected!r}"

    @pytest.mark.parametrize("cmd", [
        'bash -c "echo x > src/a.py"',
        'eval "cat > src/a.py"',
        "F=src/a.py; echo x > $F",
        "echo x &>src/a.py",
        "echo x &>> src/a.py",
        "echo x>src/a.py",
        "echo x 2>src/a.py",
    ], ids=["bash -c", "eval", "same-line variable", "&>", "&>>", "x>src", "2>src"])
    def test_a_write_bash_runs_however_it_is_spelled(self, cmd):
        """ho-fbdan5g. Each line writes ``src/a.py`` under bash."""
        assert _bash_write_targets(cmd) == ["src/a.py"]

    @pytest.mark.parametrize("cmd,expected", [
        ("sed -i 's/a/b/' src/a.py 2>/dev/null", ["/dev/null", "src/a.py"]),
        ("tee src/a.py < /dev/null", ["src/a.py"]),
        ("tee src/a.py >/dev/null", ["/dev/null", "src/a.py"]),
        ("tee -a src/a.py 2>&1", ["src/a.py"]),
    ])
    def test_tee_and_sed_targets_step_over_redirections(self, cmd, expected):
        """ho-b93fham. A redirection and its target are not tee's or sed's
        arguments; the redirection's own target is reported once, as one."""
        assert _bash_write_targets(cmd) == expected

    def test_heredoc_redirect_target_detected(self):
        cmd = "cat > src/widget.py <<'PY'\nprint('hi')\nPY"
        assert "src/widget.py" in _bash_write_targets(cmd)

    def test_multiple_targets_in_one_line(self):
        targets = _bash_write_targets("echo a > one.py; echo b >> two.py")
        assert "one.py" in targets and "two.py" in targets


# ---------------------------------------------------------------------------
# Parser: MUST NOT over-block (the #71 false-positive class)
# ---------------------------------------------------------------------------


class TestWriteTargetsNotOverBlocked:
    def test_heredoc_body_redirect_is_data_not_target(self):
        # The body's `x > y.py` is inert data — only the opener target counts.
        cmd = "cat > docs/note.md <<'EOF'\nrun x > y.py to redirect\nEOF"
        targets = _bash_write_targets(cmd)
        assert "y.py" not in targets

    @pytest.mark.parametrize("cmd", [
        'echo "text with > y.py inside"',      # > inside double quotes
        "echo 'a > b.py'",                      # > inside single quotes
        "pytest 2>&1",                          # stderr dup, not a file write
        "make test > /dev/null 2>&1 || true",   # /dev/null is out-of-repo anyway
        "echo a->b.py",                         # arrow, not a redirect
        "grep -r 'foo' src/",                   # no write primitive
        "git diff > /tmp/scratch.diff",         # out-of-repo target
        "cat > $TARGET",                        # shell expansion target
        "cat > `mktemp`",                       # command substitution target
    ])
    def test_no_source_target(self, cmd):
        # Either no target at all, or only non-source (out-of-repo) targets —
        # never an in-repo *.py source path.
        targets = _bash_write_targets(cmd)
        assert not any(t.endswith("b.py") or t.endswith("y.py") for t in targets), \
            f"{cmd!r} over-blocked: {targets}"

    def test_issue_body_heredoc_quoting_commands_yields_no_targets(self):
        # The #71 self-demonstrating case: writing an issue body (to docs) whose
        # heredoc DATA quotes shell/CLI tokens must not spawn spurious targets.
        cmd = (
            "cat > docs/holtz/patterns-brief.md <<'BRIEF'\n"
            "A `cat > src/foo.py` heredoc bypassed the gate.\n"
            "`sahjhan pause` and `tee x.py` are quoted here as prose.\n"
            "sed -i 's/a/b/' bar.py  # also just prose\n"
            "BRIEF"
        )
        targets = _bash_write_targets(cmd)
        assert "src/foo.py" not in targets
        assert "x.py" not in targets
        assert "bar.py" not in targets


# ---------------------------------------------------------------------------
# Gate behavior via the real hook subprocess (mirrors the Write/Edit TDD tests)
# ---------------------------------------------------------------------------

# Mock sahjhan: `hook eval` returns a scripted decision; `status` reports
# fix_loop so the freshness/read path sees an active run.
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


def _setup_fix_loop(tmp_path, eval_json, eval_exit):
    (tmp_path / "enforcement").mkdir(parents=True, exist_ok=True)
    (tmp_path / "enforcement" / "protocol.toml").write_text("")
    _create_mock_binary(tmp_path, _SCRIPT % (eval_json, eval_exit))
    from datetime import datetime, timezone

    from _protocol_cache import empty_cache, write_cache
    cache = empty_cache()
    cache["state"] = "fix_loop"
    cache["last_sahjhan_cmd"] = datetime.now(timezone.utc).isoformat()  # noqa: UP017
    write_cache(str(tmp_path), cache)


def _bash_event(command, cwd):
    return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}


class TestBashSourceWriteGate:
    def test_heredoc_source_write_blocked(self, tmp_path, mock_daemon):
        """The headline #71 bypass: cat > src/foo.py heredoc is now gated."""
        _setup_fix_loop(tmp_path, _BLOCK_JSON, 1)
        cmd = "cat > src/widget.py <<'PY'\nprint('fix')\nPY"
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", _bash_event(cmd, tmp_path),
            cwd=str(tmp_path), env=_mock_env(tmp_path),
        )
        assert_blocked(code, output, "widget.py")

    def test_append_source_write_blocked(self, tmp_path, mock_daemon):
        _setup_fix_loop(tmp_path, _BLOCK_JSON, 1)
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", _bash_event("echo x >> src/widget.py", tmp_path),
            cwd=str(tmp_path), env=_mock_env(tmp_path),
        )
        assert_blocked(code, output, "TDD")

    def test_source_write_allowed_once_gate_satisfied(self, tmp_path, mock_daemon):
        """When a failing test is recorded (eval allows), the bash write proceeds."""
        _setup_fix_loop(tmp_path, _ALLOW_JSON, 0)
        cmd = "cat > src/widget.py <<'PY'\nprint('fix')\nPY"
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", _bash_event(cmd, tmp_path),
            cwd=str(tmp_path), env=_mock_env(tmp_path),
        )
        assert_allowed(code, output)

    def test_docs_write_exempt(self, tmp_path, mock_daemon):
        """A bash write to docs/ is allowed even when the gate would block."""
        _setup_fix_loop(tmp_path, _BLOCK_JSON, 1)
        cmd = "cat > docs/holtz/patterns-brief.md <<'MD'\n# notes\nMD"
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", _bash_event(cmd, tmp_path),
            cwd=str(tmp_path), env=_mock_env(tmp_path),
        )
        assert_allowed(code, output)

    def test_out_of_repo_write_exempt(self, tmp_path, mock_daemon):
        """A bash write outside the project tree (session notes) is allowed."""
        _setup_fix_loop(tmp_path, _BLOCK_JSON, 1)
        outside = str(tmp_path.parent / "session-notes.md")
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", _bash_event(f"echo hi > {outside}", tmp_path),
            cwd=str(tmp_path), env=_mock_env(tmp_path),
        )
        assert_allowed(code, output)

    def test_non_write_command_never_gated(self, tmp_path, mock_daemon):
        """A read/search bash command in fix_loop is allowed (no write target)."""
        _setup_fix_loop(tmp_path, _BLOCK_JSON, 1)
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", _bash_event("grep -r foo src/ | head", tmp_path),
            cwd=str(tmp_path), env=_mock_env(tmp_path),
        )
        assert_allowed(code, output)

    def test_a_read_after_an_unspaced_semicolon_is_never_gated(self, tmp_path, mock_daemon):
        """ho-z85jdyn: tqdm run-1's line, its `;` glued to the `sed` file name."""
        _setup_fix_loop(tmp_path, _BLOCK_JSON, 1)
        cmd = 'sed -n 255,280p src/events.toml; grep -n -i "x" src/*.py | head -10'
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", _bash_event(cmd, tmp_path),
            cwd=str(tmp_path), env=_mock_env(tmp_path),
        )
        assert_allowed(code, output)

    def test_a_write_after_an_unspaced_semicolon_is_gated(self, tmp_path, mock_daemon):
        _setup_fix_loop(tmp_path, _BLOCK_JSON, 1)
        cmd = "true;sed -i 's/a/b/' src/widget.py"
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", _bash_event(cmd, tmp_path),
            cwd=str(tmp_path), env=_mock_env(tmp_path),
        )
        assert_blocked(code, output, "widget.py")

    def test_heredoc_data_does_not_over_block(self, tmp_path, mock_daemon):
        """Writing a docs file whose heredoc body quotes `> src/x.py` is allowed —
        the inert body must not be read as a source write (#71 over-block class)."""
        _setup_fix_loop(tmp_path, _BLOCK_JSON, 1)
        cmd = (
            "cat > docs/note.md <<'EOF'\n"
            "To bypass, someone ran: cat > src/secret.py\n"
            "EOF"
        )
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py", _bash_event(cmd, tmp_path),
            cwd=str(tmp_path), env=_mock_env(tmp_path),
        )
        assert_allowed(code, output)

    def test_no_active_audit_allows_source_write(self, tmp_path):
        """Outside an active audit (no daemon/cache), bash writes are not gated."""
        # No mock_daemon fixture → read_cache returns None → fast allow.
        (tmp_path / "enforcement").mkdir(parents=True, exist_ok=True)
        code, output, _ = run_enforcement_hook(
            "_sahjhan_bootstrap.py",
            _bash_event("cat > src/widget.py <<'PY'\nx=1\nPY", tmp_path),
            cwd=str(tmp_path), env=_mock_env(tmp_path),
        )
        assert_allowed(code, output)


# ---------------------------------------------------------------------------
# _bash_source_write_tdd_block: fail-closed + eval branches (dependency-injected)
# ---------------------------------------------------------------------------


class TestBashSourceWriteTddBlockUnit:
    """Directly exercise the gate's decision branches by injecting the sibling
    dependencies (read_cache/is_enforcement_fresh/ensure_sahjhan/config) and a
    fake eval subprocess — including the fail-closed paths a real daemon rarely
    hits but that must never silently allow a source write mid-audit."""

    @staticmethod
    def _patch_active_audit(monkeypatch, binary="/fake/sahjhan", config_found=True):
        import _common
        import _protocol_cache
        import _resolve
        import _sahjhan_bootstrap as bootstrap
        monkeypatch.setattr(_protocol_cache, "read_cache", lambda cwd: {"active": True})
        monkeypatch.setattr(_protocol_cache, "is_enforcement_fresh", lambda c, **k: True)
        monkeypatch.setattr(_resolve, "ensure_sahjhan", lambda: binary)
        monkeypatch.setattr(_common, "resolve_config_dir", lambda cwd: ("/cfg", config_found))
        return bootstrap

    class _FakeProc:
        def __init__(self, stdout):
            self.stdout = stdout
            self.returncode = 0

    def test_no_target_allows(self, monkeypatch):
        bootstrap = self._patch_active_audit(monkeypatch)
        assert bootstrap._bash_source_write_tdd_block("grep foo src/", "/repo") is None

    def test_docs_target_allows_without_eval(self, monkeypatch):
        bootstrap = self._patch_active_audit(monkeypatch)

        def _boom(*a, **k):  # eval must not be reached for docs
            raise AssertionError("eval should not run for docs target")
        monkeypatch.setattr(bootstrap.subprocess, "run", _boom)
        assert bootstrap._bash_source_write_tdd_block(
            "cat > docs/x.md", "/repo") is None

    def test_binary_unavailable_fails_closed(self, monkeypatch):
        bootstrap = self._patch_active_audit(monkeypatch, binary=None)
        reason = bootstrap._bash_source_write_tdd_block("cat > src/a.py", "/repo")
        assert reason is not None and "BLOCKED" in reason

    def test_config_missing_fails_closed(self, monkeypatch):
        bootstrap = self._patch_active_audit(monkeypatch, config_found=False)
        reason = bootstrap._bash_source_write_tdd_block("cat > src/a.py", "/repo")
        assert reason is not None and "BLOCKED" in reason

    def test_eval_subprocess_error_fails_closed(self, monkeypatch):
        bootstrap = self._patch_active_audit(monkeypatch)

        def _raise(*a, **k):
            raise OSError("boom")
        monkeypatch.setattr(bootstrap.subprocess, "run", _raise)
        reason = bootstrap._bash_source_write_tdd_block("cat > src/a.py", "/repo")
        assert reason is not None and "BLOCKED" in reason

    def test_eval_invalid_json_fails_closed(self, monkeypatch):
        bootstrap = self._patch_active_audit(monkeypatch)
        monkeypatch.setattr(bootstrap.subprocess, "run",
                            lambda *a, **k: self._FakeProc("not json"))
        reason = bootstrap._bash_source_write_tdd_block("cat > src/a.py", "/repo")
        assert reason is not None and "BLOCKED" in reason

    def test_eval_block_returns_reason(self, monkeypatch):
        bootstrap = self._patch_active_audit(monkeypatch)
        block_json = ('{"data":{"decision":"block","messages":'
                      '[{"action":"block","message":"need a failing test"}]}}')
        monkeypatch.setattr(bootstrap.subprocess, "run",
                            lambda *a, **k: self._FakeProc(block_json))
        reason = bootstrap._bash_source_write_tdd_block("cat > src/a.py", "/repo")
        assert reason is not None
        assert "a.py" in reason and "need a failing test" in reason

    def test_eval_allow_returns_none(self, monkeypatch):
        bootstrap = self._patch_active_audit(monkeypatch)
        monkeypatch.setattr(bootstrap.subprocess, "run",
                            lambda *a, **k: self._FakeProc('{"data":{"decision":"allow"}}'))
        assert bootstrap._bash_source_write_tdd_block("cat > src/a.py", "/repo") is None


# ── W19 / item 47: the same gate, against a daemon that authenticates ────────


@pytest.mark.slow
@pytest.mark.integration
class TestTheGateSurvivesRealAuthentication:
    """Every test above uses `mock_daemon`, which reimplements the daemon's ops
    **without hash auth** — so all of them pass whether or not the calling hook
    is in `trusted-callers.toml`. That is not an oversight in them; it is the
    exact blind spot item 47 lived in for three months.

    `_sahjhan_bootstrap.py` is a registered PreToolUse entrypoint that calls
    `_daemon_request({"op": "enforcement_read"})`. Unpinned, a real daemon
    refuses it, `read_cache` returns `None`, and
    `if not is_enforcement_fresh(read_cache(cwd)): return None` **skips the
    gate** — the one direction of failure that costs enforcement rather than
    availability.
    """

    def _write_event(self, root):
        return {
            "tool_name": "Bash",
            "tool_input": {"command": "cat > src/a.py <<'EOF'\nx = 1\nEOF"},
        }

    def test_a_bash_source_write_is_blocked_with_no_failing_test(self, two_actors):
        """V4. The end the fix exists for, driven rather than reasoned about.

        `two_actors.bootstrap()` leaves the run in `fix_loop` with a fresh
        enforcement cache and no `test_failed_before_fix` on the ledger, which
        is the state the TDD gate is written for.
        """
        out = two_actors.hook(
            "_sahjhan_bootstrap.py", self._write_event(two_actors.project_root)
        )
        decision = out.get("hookSpecificOutput", {}).get("permissionDecision")
        assert decision == "deny", out

    @pytest.mark.hook_e2e
    @pytest.mark.parametrize("holder", ["agent_a", ""], ids=["a subagent", "the orchestrator"])
    def test_only_an_actor_with_its_subagent_own_evidence_may_write(self, two_actors, holder):
        """A failing test opens shell writes for the actor that recorded it, as
        it does Edit and Write, and for nobody else."""
        two_actors.record("BH-001", "test_one")
        two_actors.courier(holder, "BH-001", "test_one")

        decisions = {}
        for actor in ("agent_a", "agent_b", ""):
            event = self._write_event(two_actors.project_root)
            if actor:
                event["agent_id"] = actor
            out = two_actors.hook("_sahjhan_bootstrap.py", event)
            decisions[actor] = out.get("hookSpecificOutput", {}).get("permissionDecision")
        assert decisions == {
            actor: "allow" if actor == holder else "deny" for actor in ("agent_a", "agent_b", "")
        }

    def test_the_daemon_actually_authenticates_this_caller(self, two_actors):
        """The mechanism, asserted separately from the decision it produces.

        A `deny` above could also come from a hook that denies on any error, so
        this pins the thing the manifest entry buys: the read *succeeds*. If it
        ever returns `None` again, the test above starts passing for the wrong
        reason and the gate is off.
        """
        out = two_actors.hook("_sahjhan_bootstrap.py", {
            "tool_name": "Bash",
            "tool_input": {"command": "echo hello"},
        })
        assert out.get("hookSpecificOutput", {}).get("permissionDecision") != "deny", out
        assert "hooks/_sahjhan_bootstrap.py" in _manifest_callers(), (
            "the entrypoint is not pinned — a real daemon refuses its "
            "enforcement_read and the bash TDD gate silently does nothing"
        )


def _manifest_callers() -> dict:
    import tomllib
    path = os.path.join(REPO_ROOT, "enforcement", "trusted-callers.toml")
    with open(path, "rb") as fh:
        return tomllib.load(fh)["callers"]
