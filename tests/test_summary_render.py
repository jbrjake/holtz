"""SUMMARY.md is written when the run converges, and not before.

Its existence is how a later session knows that a prior run completed (the
resume steps in SKILL.md), so both halves are the claim. `confirm_convergence`
emits `run_converged`, and the render fires on that event.

Driven through the real binary, one command at a time as a run takes them. A
bare `sahjhan render` writes every target and ignores triggers, so it can say
nothing about when the file appears.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "enforcement" / "hooks"))
sys.path.insert(0, str(REPO_ROOT / "tests"))

from seeded_plugin import make_seeded_plugin, seed  # noqa: E402

_CONTEXT = ["--field", "project=tqdm", "--field", "run=1", "--field", "auditor=holtz"]


class _Audit:
    """Run 1 of an audit of `tqdm`, past `run_start`."""

    def __init__(self, root: Path, plugin_parent: Path) -> None:
        from _resolve import ensure_sahjhan

        binary = ensure_sahjhan()
        if not binary:
            pytest.skip("sahjhan binary not available")
        self.binary = binary
        self.root = root
        self.config_dir = make_seeded_plugin(plugin_parent) / "enforcement"
        self.summary = root / "docs" / "holtz" / "SUMMARY.md"
        self.sah("init")
        self.sah("ledger", "create", "--from", "run", "1", "--activate")
        self.sah("transition", "run_start")

    def sah(self, *args: str) -> str:
        result = subprocess.run(
            [self.binary, "--config-dir", str(self.config_dir), *args],
            cwd=self.root, capture_output=True, text=True, timeout=60,
        )
        assert result.returncode == 0, f"{args}\n{result.stdout}\n{result.stderr}"
        return result.stdout

    def file(self, finding_id: str, severity: str = "HIGH", description: str = "d") -> None:
        self.sah(
            "event", "finding", *_CONTEXT, "--field", "phase=audit", "--field", "step=7",
            "--field", f"id={finding_id}", "--field", f"severity={severity}",
            "--field", "category=bug", "--field", "location=a.py:1",
            "--field", "perspective=component", "--field", "predicted_by=none",
            "--field", "reachability=user_reachable", "--field", f"description={description}",
        )

    def resolve(self, finding_id: str) -> None:
        self.sah(
            "event", "finding_resolved", *_CONTEXT, "--field", "phase=fix_loop",
            "--field", "step=10", "--field", f"id={finding_id}",
            "--field", "commit_hash=abc1234",
        )


@pytest.fixture
def audit(tmp_path, tmp_path_factory) -> _Audit:
    return _Audit(tmp_path, tmp_path_factory.mktemp("plugin"))


@pytest.mark.slow
@pytest.mark.integration
class TestWhenItIsWritten:

    def test_summary_is_written_at_convergence_and_not_before(self, audit: _Audit) -> None:
        audit.file("BH-001")
        assert not audit.summary.exists(), "a finding wrote it"
        audit.resolve("BH-001")
        assert not audit.summary.exists(), "a resolution wrote it"
        audit.sah(*seed("final_sweep_clean"))
        assert not audit.summary.exists(), "a transition before convergence wrote it"

        audit.sah("transition", "confirm_convergence")

        assert audit.summary.exists(), (
            "the run converged and SUMMARY.md was not written, so no later "
            "session can tell that this run completed"
        )
        text = audit.summary.read_text(encoding="utf-8")
        assert "**Project:** tqdm" in text
        assert "**Run:** 1" in text
        assert "**State:** Converged" in text


@pytest.mark.contract
class TestTheResumeStepsReadIt:
    """The run is still open when the file appears: Steps 17-20 follow it."""

    @staticmethod
    def _edges() -> dict[tuple[str, str], str]:
        text = (REPO_ROOT / "skills" / "holtz" / "SKILL.md").read_text(encoding="utf-8")
        section = text.split("## Lifecycle: Resuming Prior Runs", 1)[1]
        dot = re.search(r"```dot\n(.*?)```", section, re.S)
        assert dot, "the resume section has no diagram"
        return {
            (a, b): label
            for a, b, label in re.findall(
                r'^\s*(\w+)\s*->\s*(\w+)(?:\s*\[label="([^"]*)"\])?', dot[1], re.M)
        }

    def test_an_active_run_is_checked_for_before_the_summary(self) -> None:
        edges = self._edges()
        assert ("check", "status") in edges, (
            "the diagram asks whether SUMMARY.md exists before it asks whether a "
            "run is active, so a run cleared between convergence and finalize is "
            "taken for a finished one and never finalized"
        )
        assert edges.get(("status", "resume_status")) == "yes"
        assert edges.get(("status", "summary")) == "no"
        assert edges.get(("summary", "ask")) == "yes"
        assert edges.get(("summary", "recon")) == "no"
