"""`phase-fix-loop.md`'s convergence diagram draws the flow the gates check.

A lens completes through `set complete perspective`, whose gates are
`lens_critical_resolved` and `lens_user_reachable_high_closed` plus the quiz,
the full-suite green and the linter. After the last lens, Step 15 hardens the
fault-injected findings, runs Step 16's resweep inside `final_sweep`, and
either takes its findings back with `sweep_dirty` or attempts `converge`.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract

DOC = Path(__file__).resolve().parent.parent / "skills" / "holtz" / "references" / "phase-fix-loop.md"


def _dot() -> str:
    blocks = re.findall(r"```dot\n(.*?)```", DOC.read_text(encoding="utf-8"), re.S)
    assert len(blocks) == 1, f"expected one dot block in phase-fix-loop.md, found {len(blocks)}"
    return blocks[0]


def _labels() -> dict[str, str]:
    return dict(re.findall(r'^\s*(\w+)\s*\[label="([^"]*)"', _dot(), re.M))


def _edges() -> set[tuple[str, str]]:
    return set(re.findall(r"^\s*(\w+)\s*->\s*(\w+)", _dot(), re.M))


def test_a_lens_is_clean_when_its_criticals_and_reachable_highs_are_closed() -> None:
    label = _labels()["lens_clean"]
    missing = [w for w in ("CRITICAL", "HIGH", "quiz", "suite") if w not in label]
    assert not missing, f"the lens-clean test omits {missing}: {label!r}"


@pytest.mark.parametrize("drawn", ["phase-fix-loop.md", "holtz-convergence.svg"])
def test_only_what_converge_refuses_sends_a_final_sweep_back(drawn: str) -> None:
    """RULED (Jon, 2026-12-24). The README shows the svg."""
    if drawn.endswith(".svg"):
        text = (DOC.parents[3] / "docs" / "diagrams" / drawn).read_text(encoding="utf-8")
    else:
        text = _labels()["clean"]
    assert "New findings?" not in text
    assert "New CRITICAL or" in text and "reachable HIGH?" in text


def test_a_completed_lens_goes_straight_to_the_all_lenses_check() -> None:
    assert ("mark", "all_done") in _edges(), (
        "after `set complete perspective` the diagram does not ask whether all "
        "lenses are complete"
    )


@pytest.mark.parametrize("sweep", ["gap_fill", "focused", "full_sweep"])
def test_a_sweep_reaches_the_fixes_by_the_state_it_ran_in(sweep: str) -> None:
    """`lens_rotate` leaves the run in `audit`, whose way out is `fix_loop_start`.
    The first lens, and every second sweep, runs in `fix_loop` and needs none."""
    after = {b for a, b in _edges() if a == sweep}
    assert after == {"swept_in"}
    assert "audit" in _labels()["swept_in"]
    ways = {b for a, b in _edges() if a == "swept_in"}
    assert ways == {"to_fixes", "handover"}
    assert "fix_loop_start" in _labels()["to_fixes"]


@pytest.mark.parametrize("edge", [
    ("recover", "handover"),
    ("handover", "fix_loop"),
    ("breaker", "handover"),
    ("handover", "swept"),
    ("swept", "scope_check"),
    ("swept", "lens_clean"),
    ("lens_clean", "scope_check"),
])
def test_the_fixes_hand_over_to_the_lens_sweeps(edge: tuple[str, str]) -> None:
    assert edge in _edges(), f"the diagram has no {edge[0]} -> {edge[1]} edge"


def test_a_lens_that_is_not_clean_does_not_end_the_window() -> None:
    """After the `/clear` the run would be back at the fixes, still unswept."""
    assert ("lens_clean", "boundary") not in _edges()


@pytest.mark.parametrize("drawn", ["phase-fix-loop.md", "holtz-convergence.svg"])
def test_the_hand_over_is_drawn_at_the_line_converge_draws(drawn: str) -> None:
    if drawn.endswith(".svg"):
        text = (DOC.parents[3] / "docs" / "diagrams" / drawn).read_text(encoding="utf-8")
    else:
        text = _labels()["handover"]
        assert "MEDIUM" not in text and "LOW" not in text
    assert "Open CRITICAL or" in text and "reachable HIGH?" in text


@pytest.mark.parametrize("edge", [
    ("all_done", "harden"),
    ("harden", "final"),
    ("final", "clean"),
    ("clean", "back"),
    ("clean", "gate"),
    ("gate", "converged"),
    ("gate", "back"),
    ("back", "fix_loop"),
])
def test_the_final_sweep_hardens_resweeps_then_gates(edge: tuple[str, str]) -> None:
    assert edge in _edges(), f"the diagram has no {edge[0]} -> {edge[1]} edge"
