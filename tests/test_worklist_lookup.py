"""Holtz's own procedure reads the worklist with `findings.py`, never the file.

`docs/holtz/PUNCHLIST.md` is rendered as a six-column table.
`validate_punchlist.py` parses `### BH-NNN:` prose blocks and exits
``ERROR: No punchlist items found`` on the render — verified against a real
rendered punchlist, not inferred. So any Holtz step that reads the worklist
through that parser is a mandated command that always fails, which is why
`findings.py` was written.

P0.4 removed those calls from the fix loop and missed the convergence loop,
where the invocation used a `<path>` placeholder rather than a managed
filename and so matched no path-based check. The invariant with teeth is not
about paths: it is that Holtz's procedure has exactly one worklist lookup.

Justine is exempt. `docs/holtz/justine/` is her own tree, nothing renders it,
and her punchlist really is the prose format this parser wants.
"""
from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
REFERENCES = REPO_ROOT / "skills" / "holtz" / "references"

# Flags that mean "read the worklist through this parser", as opposed to
# validating a prose punchlist's structure.
READ_MODES = ("--filter-status", "--render", "--resolved-before")

JUSTINE_OWNED = {"justine-skill.md", "status-file-format.md"}


def _holtz_procedure() -> list[Path]:
    """The documents that drive a Holtz run's own steps."""
    files = sorted(REFERENCES.glob("phase-*.md"))
    files += [REFERENCES / "step-10-fix-loop.md"]
    files = [f for f in files if f.name not in JUSTINE_OWNED]
    assert files, "no phase documents found — the glob is wrong"
    return files


def test_no_holtz_step_reads_the_worklist_through_the_prose_parser():
    offenders = []
    for path in _holtz_procedure():
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "validate_punchlist.py" not in line:
                continue
            if any(flag in line for flag in READ_MODES):
                offenders.append(f"{path.relative_to(REPO_ROOT)}:{lineno} {line.strip()}")

    assert not offenders, (
        "Holtz steps read the worklist through `validate_punchlist.py`, which "
        "cannot parse the rendered punchlist:\n  " + "\n  ".join(offenders) + "\n\n"
        "Use `findings.py list` — it reads the ledger the punchlist is a view of."
    )


@pytest.mark.parametrize("name", ["phase-fix-loop.md", "phase-convergence.md"])
def test_the_loops_that_re_read_the_worklist_name_the_query(name):
    text = (REFERENCES / name).read_text(encoding="utf-8")
    assert "findings.py list" in text, (
        f"{name} re-reads the worklist each iteration but names no lookup"
    )


class TestTheResweepIsScoped:
    """Step 16 was *"Full re-run of Steps 6-8"* — the phase that produced 124
    findings in 143.7 min — run again at the end of a converging run. Its own
    stated job is catching what the fixes introduced, which is a file set the
    run can name."""

    def _step_16(self) -> list[str]:
        text = (REFERENCES / "phase-convergence.md").read_text(encoding="utf-8")
        assert "### Step 16" in text, "phase-convergence.md has no Step 16"
        return text.split("### Step 16", 1)[1].splitlines()

    def test_the_changed_files_are_derived_before_the_sweep_is_dispatched(self):
        """The document's own order: a sweep dispatched before the scope is
        derived is the full sweep with extra steps."""
        lines = self._step_16()
        diff = next((i for i, ln in enumerate(lines) if "git diff" in ln), None)
        dispatch = next((i for i, ln in enumerate(lines)
                         if "ispatch" in ln), None)

        assert diff is not None, "Step 16 never derives the files the run changed"
        assert dispatch is not None, "Step 16 never dispatches the sweep"
        assert diff < dispatch, (
            f"Step 16 dispatches the sweep at line {dispatch} before deriving "
            f"its scope at line {diff}"
        )

    def test_the_scope_widens_to_dependents(self):
        """A fix in one file can break its callers, so the changed set alone is
        not the affected set."""
        body = "\n".join(self._step_16())
        assert "blast_radius" in body, (
            "Step 16 sweeps only the changed files — nothing widens the scope "
            "to what depends on them"
        )


def _step_15() -> list[str]:
    text = (REFERENCES / "phase-convergence.md").read_text(encoding="utf-8")
    assert "### Step 15" in text and "### Step 16" in text
    return text.split("### Step 15", 1)[1].split("### Step 16", 1)[0].splitlines()


def _first(lines: list[str], needle: str) -> int:
    index = next((i for i, ln in enumerate(lines) if needle in ln), None)
    assert index is not None, f"Step 15 never mentions {needle!r}"
    return index


@pytest.mark.contract
class TestTheResweepRunsInsideTheFinalSweep:
    """`sweep_dirty` (`final_sweep -> fix_loop`) is the only edge that takes a
    sweep's findings back to the fix loop. `converge` leaves `final_sweep`, and
    `confirm_convergence` enters `converged`, which renders SUMMARY.md and whose
    only exit is `finalize`. So Step 15 has to run Step 16 between the
    hardening batch, whose commits the resweep covers, and `transition
    converge`."""

    def test_step_15_runs_the_resweep_between_hardening_and_converge(self):
        lines = _step_15()
        hardening = _first(lines, "hardening_batch.py")
        resweep = _first(lines, "Step 16")
        converge = _first(lines, "transition converge")
        assert hardening < resweep < converge, (
            f"Step 15 hardens at line {hardening}, runs Step 16 at line "
            f"{resweep} and attempts converge at line {converge}; the resweep "
            f"belongs after the hardening batch and before converge"
        )

    def test_the_resweep_step_sends_its_findings_back_with_sweep_dirty(self):
        lines = _step_15()
        resweep = lines[_first(lines, "Step 16")]
        assert "transition sweep_dirty" in resweep, (
            f"Step 15 runs the resweep without saying what its findings do: "
            f"{resweep.strip()!r}"
        )

    def test_what_sends_a_final_sweep_back_is_what_converge_refuses(self):
        """RULED (Jon, 2026-12-24): a CRITICAL or a `user_reachable` HIGH, the line
        `converge` draws. Run 2's last extra round was for two LOWs."""
        lines = _step_15()
        resweep = lines[_first(lines, "Step 16")]
        sent_back = resweep[:resweep.index("transition sweep_dirty")]
        assert "CRITICAL" in sent_back and "`user_reachable` HIGH" in sent_back, resweep
        assert "any finding" not in sent_back
        assert "MEDIUM" not in sent_back and "LOW" not in sent_back
        assert "Leave other MEDIUM and LOW findings open" in resweep
        # `no_open_fault_injected` holds at every severity, and its way through is
        # the batch, which runs without leaving `final_sweep`.
        assert "`fault_injected` finding goes through step 3 again" in resweep
        converge = lines[_first(lines, "transition converge")]
        for gate in ("all_critical_resolved", "all_user_reachable_high_closed",
                     "no_open_fault_injected"):
            assert gate in converge, converge

    def test_convergence_hands_off_to_finalize_not_to_the_resweep(self):
        lines = _step_15()
        confirm = lines[_first(lines, "transition confirm_convergence")]
        assert "Step 16" not in confirm, (
            f"Step 15 sends the run to Step 16 from `converged`, where nothing "
            f"the resweep finds can go back: {confirm.strip()!r}"
        )
        assert "Step 17" in confirm, (
            f"`confirm_convergence` names no next step: {confirm.strip()!r}"
        )


@pytest.mark.contract
def test_a_blocked_converge_returns_to_the_fix_loop_before_ending_the_iteration():
    """A refused `converge` leaves the run in `final_sweep`, whose only edges
    are `converge` and `sweep_dirty`; `iteration_boundary` leaves `fix_loop`.
    So the not-converged branch runs `sweep_dirty` before the checkpoint and
    the boundary."""
    lines = _step_15()
    branch = lines[_first(lines, "not converged for other reasons")]
    steps = ("transition sweep_dirty", "ledger checkpoint", "transition iteration_boundary")
    missing = [s for s in steps if s not in branch]
    assert not missing, f"the not-converged branch never runs {missing}: {branch.strip()!r}"
    dirty, checkpoint, boundary = (branch.index(s) for s in steps)
    assert dirty < boundary, (
        "the not-converged branch runs `iteration_boundary` before "
        "`sweep_dirty`; `iteration_boundary` has no edge out of `final_sweep`"
    )
    assert dirty < checkpoint < boundary, (
        "the pre-clear checkpoint belongs between `sweep_dirty` and "
        "`iteration_boundary`"
    )
