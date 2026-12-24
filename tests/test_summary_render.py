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

    def defer(self, finding_id: str) -> None:
        self.sah(
            "event", "finding_deferred", *_CONTEXT, "--field", "phase=fix_loop",
            "--field", "step=10", "--field", f"id={finding_id}",
            "--field", "reason=low_priority",
        )

    def converged_summary(self) -> str:
        self.sah(*seed("final_sweep_clean"))
        self.sah("transition", "confirm_convergence")
        return self.summary.read_text(encoding="utf-8")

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


def _table(text: str, heading: str) -> dict[str, list[str]]:
    """The table under ``## heading``: first cell to the rest, body rows only."""
    section = text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]
    rows = [ln.strip() for ln in section.splitlines() if ln.strip().startswith("|")]
    assert len(rows) >= 2, f"no table under {heading!r}:\n{section}"
    body = [[cell.strip() for cell in row.strip("|").split("|")] for row in rows[2:]]
    keyed = {row[0]: row[1:] for row in body}
    assert len(keyed) == len(body), f"a row of {heading!r} is repeated: {body}"
    return keyed


@pytest.mark.slow
@pytest.mark.integration
class TestTheCounts:
    """One bucket per finding id, resolved before deferred: STATUS.md's rule."""

    def test_a_refiled_finding_is_counted_once_by_distinct_id(self, audit: _Audit) -> None:
        """Filing under an existing id corrects the finding, so the latest
        filing is the one counted, in every table."""
        audit.file("BH-001", severity="HIGH")
        audit.file("BH-001", severity="LOW")
        audit.file("BH-002", severity="HIGH")
        audit.file("BJ-001", severity="HIGH", description="first")
        audit.file("BJ-001", severity="HIGH", description="corrected")
        audit.resolve("BH-002")

        text = audit.converged_summary()

        results = _table(text, "Results")
        assert results["Total findings"] == ["3"]
        assert results["Resolved"] == ["1"]
        assert results["Open at convergence"] == ["2"]
        assert _table(text, "Findings by Severity") == {
            "HIGH": ["2", "1", "0"], "LOW": ["1", "0", "0"],
        }
        assert _table(text, "Findings by Perspective") == {"component": ["3", "1", "0"]}
        assert _table(text, "Justine Findings") == {
            "BJ-001": ["HIGH", "component", "corrected"],
        }

    def test_a_finding_deferred_and_then_fixed_is_resolved_only(self, audit: _Audit) -> None:
        """`fix_commit` does not ask whether the finding was deferred, so an id
        can be in both sets."""
        audit.file("BH-001", severity="LOW")
        audit.file("BH-002", severity="LOW")
        audit.file("BH-003", severity="LOW")
        audit.defer("BH-001")
        audit.resolve("BH-001")
        audit.defer("BH-002")

        text = audit.converged_summary()

        results = _table(text, "Results")
        assert {k: results[k] for k in ("Resolved", "Deferred", "Open at convergence")} == {
            "Resolved": ["1"], "Deferred": ["1"], "Open at convergence": ["1"],
        }
        assert _table(text, "Findings by Severity") == {"LOW": ["3", "1", "1"]}
        assert _table(text, "Findings by Perspective") == {"component": ["3", "1", "1"]}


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
