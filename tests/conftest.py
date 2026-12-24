"""Shared fixtures for holtz tests."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parent.parent


def pytest_configure(config: pytest.Config) -> None:
    # Enable subprocess coverage collection: when --cov is active, set
    # COVERAGE_PROCESS_START so that subprocess-invoked hooks (the correct
    # test interface per CLAUDE.md) register in coverage.  The .pth file
    # installed with coverage calls coverage.process_startup() when this
    # env var is present.
    #
    # COVERAGE_FILE ensures subprocess data files land in the project root
    # (not tmp_path or wherever the subprocess cwd happens to be), so
    # pytest-cov can find and combine them.
    if config.pluginmanager.hasplugin("_cov"):
        import os
        os.environ.setdefault(
            "COVERAGE_PROCESS_START",
            str(REPO_ROOT / "pyproject.toml"),
        )
        os.environ.setdefault(
            "COVERAGE_FILE",
            str(REPO_ROOT / ".coverage"),
        )

# Add scripts directory to path so we can import the modules
sys.path.insert(0, str(Path(__file__).parent.parent / "skills" / "holtz" / "scripts"))
# Add token_profiler package parent so `import token_profiler` works everywhere
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
# Add tests directory itself so test helper modules (runner_fixtures) can be imported
sys.path.insert(0, str(Path(__file__).parent))


@pytest.fixture
def make_item():
    """Build a punchlist item markdown block with overridable fields.

    Returns a callable that accepts keyword overrides for any field.
    Unspecified fields use sensible defaults that pass validation.

    Usage::

        content = make_item()                         # valid item, all defaults
        content = make_item(severity="CRITICAL")      # override severity
        content = make_item(problem="")               # empty problem section
        content = make_item(extra_sections="**Lens:** integration\\n")
    """

    def _make_item(
        *,
        item_id: str = "BH-001",
        title: str = "Test item",
        severity: str = "HIGH",
        category: str = "bug/logic",
        location: str = "`file.py:1`",
        status: str = "OPEN",
        lens: str = "component",
        reachability: str = "user_reachable",
        extra_fields: str = "",
        problem: str = "This is a real problem that describes what went wrong in enough detail.",
        evidence: str = "Here is the evidence showing the problem with code references.",
        discovery_chain: str = "observed X → leads to Y → causes Z",
        acceptance_criteria: str = "- [ ] Fix the bug",
        validation_command: str = "echo test",
        resolution: str = "",
        wrap: bool = False,
    ) -> str:
        lines = [f"### {item_id}: {title}"]
        lines.append(f"**Severity:** {severity}")
        lines.append(f"**Category:** {category}")
        lines.append(f"**Location:** {location}")
        lines.append(f"**Status:** {status}")
        # Required since D-d: pass lens="" to build an item that omits it.
        if lens:
            lines.append(f"**Lens:** {lens}")
        # Required since item 26, and for the same reason one field over: an
        # unstated grading became `theoretical`, which auto-defers at filing.
        # Pass reachability="" to build an item that omits it.
        if reachability:
            lines.append(f"**Reachability:** {reachability}")
        if extra_fields:
            lines.append(extra_fields)
        lines.append("")
        if problem is not None:
            lines.append(f"**Problem:** {problem}")
            lines.append("")
        if evidence is not None:
            lines.append(f"**Evidence:** {evidence}")
            lines.append("")
        if discovery_chain:
            lines.append(f"**Discovery Chain:** {discovery_chain}")
            lines.append("")
        lines.append("**Acceptance Criteria:**")
        lines.append(acceptance_criteria)
        lines.append("")
        lines.append("**Validation Command:**")
        lines.append("```bash")
        lines.append(validation_command)
        lines.append("```")
        if resolution:
            lines.append("")
            lines.append(f"**Resolution:** {resolution}")
        lines.append("")

        body = "\n".join(lines)

        if wrap:
            return (
                "# Holtz Punchlist\n"
                "> Generated: 2026-03-22 | Project: test | Baseline: 10 pass, 0 fail, 0 skip\n"
                "\n## Summary\n"
                "| Severity | Open | Resolved | Deferred |\n"
                "|----------|------|----------|----------|\n"
                "\n## Patterns\n"
                "\n## Items\n\n"
                + body
            )

        return body

    return _make_item


import contextlib
import json
import os
import shutil
import signal
import tempfile
import time

from mock_enforcement_daemon import MockEnforcementDaemon


@pytest.fixture
def mock_daemon(tmp_path, monkeypatch):
    """Start a mock enforcement daemon reachable via _get_daemon_socket_path.

    macOS limits AF_UNIX paths to 104 chars, and pytest tmp_path can exceed
    that. We create the socket in a short /tmp dir and set SAHJHAN_DAEMON_SOCKET
    so both in-process and subprocess code finds the daemon.
    """
    # Create the .sahjhan dir in tmp_path (code checks for its existence)
    sahjhan_dir = tmp_path / "docs" / "holtz" / ".sahjhan"
    sahjhan_dir.mkdir(parents=True, exist_ok=True)

    # Short socket path to stay within kernel limit
    short_dir = tempfile.mkdtemp(prefix="hd_")
    socket_path = os.path.join(short_dir, "d.sock")

    daemon = MockEnforcementDaemon(socket_path)
    daemon.start()

    # Set env var so _get_daemon_socket_path returns our short path.
    # This works for both in-process imports and subprocess-based hook tests.
    monkeypatch.setenv("SAHJHAN_DAEMON_SOCKET", socket_path)

    yield daemon
    daemon.stop()
    shutil.rmtree(short_dir, ignore_errors=True)


@pytest.fixture
def worktree_cwd(tmp_path):
    """F1 — a main checkout with an ignored audit dir, plus a linked worktree.

    Yields a :class:`worktree_project.WorktreeProject`. See that module for why
    the stub binary and the scrubbed environment are part of the fixture rather
    than of each test.
    """
    from worktree_project import make_worktree_project

    project = make_worktree_project(str(tmp_path))
    yield project
    # `git worktree add` registers metadata under the main checkout's .git;
    # tmp_path removal takes both, so there is nothing to unregister.


@pytest.fixture
def two_actors(seeded_daemon):
    """F2 — several fix actors sharing one real ledger, in the loop's order.

    Yields a bootstrapped :class:`two_actors.TwoActors`; see that module for
    why the ordering and the per-actor accessors are the fixture rather than
    each test's own scaffolding.
    """
    from two_actors import TwoActors

    actors = TwoActors(seeded_daemon)
    actors.bootstrap()
    return actors


def _write_sandbox_settings(project_root: str) -> None:
    """Declare a confining sandbox for a temp project, as `holtz-start` does.

    The fuse reads *configuration*, not kernel state, so this is all it takes
    to satisfy it — which is also the honest limit of the fuse, stated in
    sahjhan's `daemon/fuse.rs`: nothing here actually confines the test
    process, and nothing needs to.
    """
    sys.path.insert(0, str(Path(__file__).parent.parent / "enforcement" / "hooks"))
    from sandbox_control import sandbox_settings

    claude_dir = os.path.join(project_root, ".claude")
    os.makedirs(claude_dir, exist_ok=True)
    with open(os.path.join(claude_dir, "settings.local.json"), "w", encoding="utf-8") as fh:
        json.dump({"sandbox": sandbox_settings(project_root)}, fh, indent=2)


@contextlib.contextmanager
def _running_daemon(plugin_root: Path):
    """Start a real sahjhan daemon on ``plugin_root``'s config.

    Requires the sahjhan binary (downloaded via ensure_sahjhan).
    Skips if the binary is unavailable.

    Uses a short /tmp path as the project root to stay under macOS's
    104-char AF_UNIX socket limit.  Runs ``sahjhan init`` and
    ``sahjhan daemon start`` with ``--config-dir`` pointing to
    ``plugin_root``'s enforcement/ directory.

    Sets up the same boundary ``holtz-start`` does, because
    ``protocol.toml`` arms sahjhan's sandbox fuse: the socket lives outside
    the project root, and the project's settings declare a confining sandbox.
    Without both, the daemon refuses every privileged operation and every
    test here fails for a reason that has nothing to do with what it checks.
    The settings body comes from ``sandbox_control.sandbox_settings`` rather
    than a copy, so a change to what the fuse demands moves production and
    this fixture together.

    Yields a dict with keys: binary, plugin_root, config_dir, hooks_dir,
    scripts_dir, project_root, sahjhan_dir, sock_path, pid, proc. The daemon
    trusts a hook only from ``hooks_dir``, so that is where a test runs one
    from.
    """
    sys.path.insert(0, str(Path(__file__).parent.parent / "enforcement" / "hooks"))
    from _resolve import ensure_sahjhan

    binary = ensure_sahjhan()
    if not binary:
        pytest.skip("sahjhan binary not available")

    config_dir = str(plugin_root / "enforcement")

    # Force /tmp (not $TMPDIR which resolves to /private/var/folders/... on
    # macOS) so the socket path stays under the 104-char AF_UNIX limit.
    project_root = tempfile.mkdtemp(prefix="sh-", dir="/tmp")
    sahjhan_dir = os.path.join(project_root, "docs", "holtz", ".sahjhan")
    socket_dir = tempfile.mkdtemp(prefix="sk-", dir="/tmp")
    sock_path = os.path.join(socket_dir, "daemon.sock")

    _write_sandbox_settings(project_root)

    # Initialize
    subprocess.run(
        [binary, "--config-dir", config_dir, "init"],
        cwd=project_root, check=True, capture_output=True, text=True,
    )

    # Start daemon (foreground-only — must be backgrounded)
    daemon_env = {**os.environ, "SAHJHAN_DAEMON_SOCKET": sock_path}
    daemon_proc = subprocess.Popen(
        [binary, "--config-dir", config_dir, "daemon", "start",
         "--idle-timeout", "30"],
        cwd=project_root, env=daemon_env,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    # Wait for socket to appear
    for _ in range(50):
        if os.path.exists(sock_path):
            break
        time.sleep(0.1)
    else:
        daemon_proc.kill()
        shutil.rmtree(project_root, ignore_errors=True)
        pytest.fail("sahjhan daemon did not create socket within 5s")

    # Copy daemon.pid → daemon-init-pid (lifecycle hooks need this)
    pid_file = os.path.join(sahjhan_dir, "daemon.pid")
    init_pid_file = os.path.join(sahjhan_dir, "daemon-init-pid")
    shutil.copy2(pid_file, init_pid_file)

    yield {
        "binary": binary,
        "plugin_root": str(plugin_root),
        "config_dir": config_dir,
        "hooks_dir": os.path.join(config_dir, "hooks"),
        "scripts_dir": os.path.join(config_dir, "scripts"),
        "project_root": project_root,
        "sahjhan_dir": sahjhan_dir,
        "sock_path": sock_path,
        "pid": daemon_proc.pid,
        "proc": daemon_proc,
    }

    # Cleanup: stop daemon, remove temp dirs. The daemon is this process's
    # child, so once it exits it stays a zombie until reaped, and `daemon stop`
    # polls `kill(pid, 0)`, which a zombie answers, for its full 5 s. Reap it
    # while stop waits.
    with contextlib.suppress(OSError):
        stopper = subprocess.Popen(
            [binary, "--config-dir", config_dir, "daemon", "stop"],
            cwd=project_root, env=daemon_env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        with contextlib.suppress(subprocess.TimeoutExpired):
            daemon_proc.wait(timeout=5)
        try:
            stopper.wait(timeout=5)
        except subprocess.TimeoutExpired:
            stopper.kill()
            stopper.wait()
    # Ensure process is dead
    if daemon_proc.poll() is None:
        daemon_proc.send_signal(signal.SIGTERM)
        try:
            daemon_proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            daemon_proc.kill()
    shutil.rmtree(project_root, ignore_errors=True)
    shutil.rmtree(socket_dir, ignore_errors=True)


@pytest.fixture
def real_daemon(monkeypatch):
    """A real daemon on the shipped config. See :func:`_running_daemon`."""
    with _running_daemon(REPO_ROOT) as daemon:
        monkeypatch.setenv("SAHJHAN_DAEMON_SOCKET", daemon["sock_path"])
        yield daemon


@pytest.fixture
def seeded_daemon(monkeypatch):
    """A real daemon on a copy of the plugin that can be put in any state.

    See :mod:`seeded_plugin` for what the copy adds, and why its hooks are the
    ones to run.
    """
    from seeded_plugin import make_seeded_plugin

    with (
        tempfile.TemporaryDirectory(prefix="pl-", dir="/tmp") as parent,
        _running_daemon(make_seeded_plugin(parent)) as daemon,
    ):
        monkeypatch.setenv("SAHJHAN_DAEMON_SOCKET", daemon["sock_path"])
        yield daemon
