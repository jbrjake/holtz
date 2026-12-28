"""W07 / item 3: lens completion is graded on the lens, not on the board.

P0.1 removed `all_findings_closed == 0` from `converge` because it was
unreachable — the audited run's open count rose 124 -> 273 and fell exactly
once — and replaced it with four conjuncts that say which findings actually
have to be closed. The identical named query stayed on
`set complete perspective`, which a run must pass **thirteen times**, once per
lens. The unreachable requirement was not removed; it was moved one door
upstream and multiplied by thirteen.

RULED (Jon, 2026-08-26), option (a): `set complete perspective` requires every
CRITICAL and every `user_reachable` HIGH **carrying this lens** to be
resolved-or-deferred. **A clean lens is not an empty board.** Lens 3 blocks on
its own open CRITICALs and ignores lens 1's open MEDIUMs — and lens 1's open
CRITICALs, which `converge` still catches run-wide.

The accepted cost is asserted here rather than left as prose: a finding filed
under an already-completed lens is caught only at `converge`
(`test_a_finding_under_a_finished_lens_is_caught_only_at_converge`). That is
the trade that stops lens 7 being answerable for lens 2's board.

Driven against a real daemon and read out of `protocol.toml` rather than
restated, so editing the config re-tests the config. `TestNonVacuity` is the
half that says these assertions discriminate: it restores the run-wide gate in
a derived config and requires the same two scenarios to block.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tomllib

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_DIR = os.path.join(REPO_ROOT, "enforcement")
sys.path.insert(0, os.path.join(REPO_ROOT, "tests"))
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))
sys.path.insert(0, os.path.join(REPO_ROOT, "enforcement", "hooks"))

import taught_commands as tc  # noqa: E402

from seeded_plugin import make_seeded_plugin, seed  # noqa: E402
from test_amplification_breaker import _named_query, _Run  # noqa: E402
from test_round_item_cap import _blocked_on  # noqa: E402

pytestmark = [pytest.mark.slow, pytest.mark.integration]

#: The lens whose completion is under test, and one it must ignore. Both are
#: real members of `[sets.perspective]` — the gate binds `{{current_perspective}}`
#: from the transition's argument, and an invented lens would test a filter
#: against a value no run can hold.
LENS = "security"
OTHER = "component"

COMPLETION = "set complete perspective"

#: The two queries this unit adds, referenced by name because the name is what
#: `gate check` prints and what the block message shares with its escape.
LENS_CRITICAL = "lens_critical_resolved"
LENS_HIGH = "lens_user_reachable_high_closed"

#: The run-wide conjuncts that must keep catching what the lens gate lets past.
RUN_WIDE_CRITICAL = "all_critical_resolved"
RUN_WIDE_FAULT_INJECTED = "no_open_fault_injected"

#: `theoretical_courier.py` fires on a `sahjhan event finding` call; the text
#: only has to be recognisable as one.
_FILE_CMD = "sahjhan event finding --field id=BH-001"


@pytest.fixture
def run(seeded_daemon):
    return _Run(seeded_daemon)


def _answer(run, name, perspective=None):
    """One named query's answer, with the lens bound the way a gate binds it."""
    sql = _named_query(name)
    if perspective is not None:
        sql = sql.replace("{{current_perspective}}", perspective)
    assert "{{" not in sql, f"{name} left a binding unresolved: {sql}"
    out = run.sah("query", sql, "--format", "json").stdout
    return str(list(json.loads(out)[0].values())[0])


def _gate_check(run, command, *args):
    """`gate check` on the active run, under the config it was made with."""
    return run.sah("gate", "check", command, *args, check=False).stdout


def _lens_gate(run, perspective=LENS):
    return _gate_check(run, COMPLETION, f"current_perspective={perspective}")


def _enter(run, state):
    """Seed a state the run would otherwise have to earn.

    A precondition, not the claim — the `final_sweep` gates are a different
    subject, and `test_fix_commit_caller_anchor` reaches `fix_loop` the same
    way for the same reason.
    """
    run.enter(state)


# ── The gate is scoped to the lens ───────────────────────────────────────────


class TestTheLensGateAsksAboutItsOwnLens:
    """V2 and V3, the two halves of the ruling.

    A filter can be wrong in two directions and only one of them is visible
    from a blocked run: stop blocking on everything (V3 alone passes for a gate
    that was simply deleted) and keep blocking on this lens (V2). Both are
    asserted, on the query and through `gate check`.
    """

    def test_a_lens_blocks_on_its_own_open_critical(self, run):
        """V2."""
        run.file("BH-001", severity="CRITICAL", perspective=LENS)

        assert _answer(run, LENS_CRITICAL, LENS) == "false"
        assert _blocked_on(_lens_gate(run), LENS_CRITICAL), (
            "an open CRITICAL filed under this lens did not block its "
            "completion"
        )

    def test_a_lens_blocks_on_its_own_open_user_reachable_high(self, run):
        """V2, the second conjunct."""
        run.file("BH-001", severity="HIGH", reachability="user_reachable",
                 perspective=LENS)

        assert _answer(run, LENS_HIGH, LENS) == "false"
        assert _blocked_on(_lens_gate(run), LENS_HIGH)

    def test_another_lenss_open_medium_does_not_block(self, run):
        """V3 — the ruling, in its mildest form."""
        run.file("BH-001", severity="MEDIUM", perspective=OTHER)

        assert _answer(run, LENS_CRITICAL, LENS) == "true"
        assert _answer(run, LENS_HIGH, LENS) == "true"
        out = _lens_gate(run)
        assert not _blocked_on(out, LENS_CRITICAL), out
        assert not _blocked_on(out, LENS_HIGH), out

    def test_another_lenss_open_critical_does_not_block_this_one(self, run):
        """V3 at its sharpest, and the half the ruling spells out.

        Lens 3 is not answerable for lens 1's board *even for a CRITICAL* —
        that one is `converge`'s to catch, run-wide, and
        `test_a_finding_under_a_finished_lens_is_caught_only_at_converge`
        asserts it still is.
        """
        run.file("BH-001", severity="CRITICAL", perspective=OTHER)

        assert _answer(run, LENS_CRITICAL, LENS) == "true"
        assert not _blocked_on(_lens_gate(run), LENS_CRITICAL)

    def test_the_gate_moves_with_the_lens_it_is_asked_about(self, run):
        """The binding is real: one board, two lenses, two different answers.

        Both directions in one test, because a query that ignored its argument
        would satisfy either half alone.
        """
        run.file("BH-001", severity="CRITICAL", perspective=LENS)
        run.file("BH-002", severity="CRITICAL", perspective=OTHER)

        assert _answer(run, LENS_CRITICAL, LENS) == "false"
        assert _answer(run, LENS_CRITICAL, OTHER) == "false"

        run.resolve("BH-001")
        assert _answer(run, LENS_CRITICAL, LENS) == "true"
        assert _answer(run, LENS_CRITICAL, OTHER) == "false", (
            "resolving this lens's CRITICAL answered for the other lens too — "
            "the filter is not reading its argument"
        )

    def test_the_lens_is_the_latest_filing(self, run):
        """D25, one field over from severity and reachability.

        A finding re-filed under another lens moves to that lens's board. It is
        the same shape the severity and reachability predicates already carry,
        and it is bounded the same way: re-filing to dodge a lens gate leaves
        the CRITICAL sitting in front of `converge`.
        """
        run.file("BH-001", severity="CRITICAL", perspective=LENS)
        assert _answer(run, LENS_CRITICAL, LENS) == "false"

        run.file("BH-001", severity="CRITICAL", perspective=OTHER)
        assert _answer(run, LENS_CRITICAL, LENS) == "true"
        assert _answer(run, LENS_CRITICAL, OTHER) == "false"
        assert _answer(run, RUN_WIDE_CRITICAL) == "false", (
            "a CRITICAL re-filed onto another lens escaped the run-wide "
            "conjunct as well — the lens scope must not be a way out"
        )


# ── What the lens gate lets past, `converge` must still catch ────────────────


class TestTheAcceptedCost:
    """V4 and V5. The trade is stated in the ruling; here it is measured."""

    def test_a_finding_under_a_finished_lens_is_caught_only_at_converge(self, run):
        """V4 — the accepted cost, both halves.

        A CRITICAL filed under a lens the run has already completed is asked
        about by no lens gate again: the only gate that would is
        `set complete perspective` for *that* lens, and the run has rotated
        past it. So the assertion is that the gate the run is actually standing
        at passes, and that `converge` does not.
        """
        run.file("BH-001", severity="CRITICAL", perspective=OTHER)

        out = _lens_gate(run, LENS)
        assert not _blocked_on(out, LENS_CRITICAL), (
            f"the lens under way answered for a finished lens's board:\n{out}"
        )

        _enter(run, "final_sweep")
        converge = _gate_check(run, "converge")
        assert _blocked_on(converge, RUN_WIDE_CRITICAL), (
            "a CRITICAL no lens gate will ever ask about again also walked "
            f"through `converge` — nothing catches it:\n{converge}"
        )

    def test_a_fault_injected_high_no_longer_blocks_a_lens(self, run):
        """V5, first half — the defect item 3 names.

        `item_is_user_reachable` refuses a `fault_injected` finding at
        `fix_commit`, and Step 15's hardening batch is taught after all
        thirteen lenses. Under the run-wide gate one such HIGH read `1` and
        blocked every lens with no escape reachable from where the block was
        printed.
        """
        run.file("BH-001", severity="HIGH", reachability="fault_injected",
                 perspective=LENS)

        assert _answer(run, LENS_HIGH, LENS) == "true"
        out = _lens_gate(run)
        assert not _blocked_on(out, LENS_HIGH), out
        assert not _blocked_on(out, LENS_CRITICAL), out

    def test_that_fault_injected_high_is_still_caught_at_converge(self, run):
        """V5, second half. Letting it past the lens gate is only safe because
        `no_open_fault_injected` refuses to converge on it."""
        run.file("BH-001", severity="HIGH", reachability="fault_injected",
                 perspective=LENS)

        assert _answer(run, RUN_WIDE_FAULT_INJECTED) == "false"
        _enter(run, "final_sweep")
        converge = _gate_check(run, "converge")
        assert _blocked_on(converge, RUN_WIDE_FAULT_INJECTED), converge


# ── The block has to name something the run can do from here ─────────────────


class TestTheBlockPrintsAnEscape:
    """V6. `intent` prose is not the claim — the escape has to be reachable
    from the state the block is printed in, and one of them is run."""

    def _intents(self):
        with open(os.path.join(CONFIG_DIR, "transitions.toml"), "rb") as fh:
            transitions = tomllib.load(fh)["transitions"]
        completion = next(t for t in transitions if t["command"] == COMPLETION)
        intents = {
            gate["query"]: gate.get("intent", "")
            for gate in completion["gates"]
            if gate.get("query") in (LENS_CRITICAL, LENS_HIGH)
        }
        # Without this the per-intent loops below iterate an empty dict and
        # pass while the gates do not exist at all.
        assert set(intents) == {LENS_CRITICAL, LENS_HIGH}, (
            f"{COMPLETION} does not carry both lens gates: {sorted(intents)}"
        )
        return transitions, intents

    def test_both_gates_carry_an_intent(self):
        """The old gate carried none at all, so the block printed no escape."""
        _, intents = self._intents()
        assert set(intents) == {LENS_CRITICAL, LENS_HIGH}
        for query, intent in intents.items():
            assert intent.strip(), f"{query} blocks with no escape"

    def test_each_intent_names_a_command_declared_from_this_state(self):
        """A block must name something reachable from its own side.

        `set complete perspective` leaves `fix_loop`, so an escape declared
        only from `pattern_analysis` or `final_sweep` would be a block naming
        an act the run cannot perform — #77's shape.
        """
        transitions, intents = self._intents()
        from_fix_loop = {
            t["command"] for t in transitions
            if t.get("from") == "fix_loop" and t.get("command")
        }
        for query, intent in intents.items():
            named = [c for c in from_fix_loop if c in intent]
            assert named, (
                f"{query}'s intent names no command declared from fix_loop: "
                f"{intent!r}"
            )

    def test_the_fix_loop_teaches_the_lens_scoped_condition(self):
        """The gate and the sequence that leads to it, in one commit.

        "When a perspective passes clean" was compatible with either gate, so
        an agent reading it would still clear the whole board — the work this
        ruling exists to stop, with a green gate saying nothing.
        """
        path = os.path.join(REPO_ROOT, "skills", "holtz", "references",
                            "phase-fix-loop.md")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        taught = text[text.index("A lens passes clean"):][:400]
        for phrase in ("filed under that lens", "other lenses", "fault_injected"):
            assert phrase in taught, f"the taught condition omits {phrase!r}"

    def test_the_escape_runs_for_a_theoretical_critical(self, run):
        """An escape that is *run*, end to end, against the real daemon.

        `theoretical` is written by a courier rather than chosen, and says no
        path to the defect was found. Without the `reason='theoretical'`
        exclusion this conjunct inherits from `all_critical_resolved`, such a
        CRITICAL has no route at all: `fix_commit` refuses it, the hardening
        batch's population is `fault_injected`, and re-grading to clear a gate
        is a forgery.
        """
        run.file("BH-001", severity="CRITICAL", reachability="theoretical",
                 perspective=LENS)
        assert _blocked_on(_lens_gate(run), LENS_CRITICAL)

        courier = subprocess.run(
            [sys.executable, os.path.join(run.d["hooks_dir"], "theoretical_courier.py")],
            input=json.dumps({
                "tool_name": "Bash",
                "tool_input": {"command": _FILE_CMD},
                "tool_response": {"output": "", "exit_code": 0},
                "cwd": run.root,
            }),
            capture_output=True, text=True, timeout=60, cwd=run.root,
            env={**os.environ, "SAHJHAN_DAEMON_SOCKET": run.d["sock_path"]},
        )
        assert courier.returncode == 0, courier.stderr
        assert "NOT recorded" not in courier.stdout, courier.stdout

        assert _answer(run, LENS_CRITICAL, LENS) == "true", (
            "the auto-deferral ran and the lens gate still refuses — the "
            "block names an act that does not clear it"
        )
        assert not _blocked_on(_lens_gate(run), LENS_CRITICAL)
        for _ in range(2):
            TestAnIterationIsACleanSweep._sweep(run)
            TestAnIterationIsACleanSweep._iterate(run)
        assert _answer(run, LENS_SWEPT, LENS) == "true", (
            "a CRITICAL the lens gate lets past dirtied the iteration"
        )

    def test_an_ordinary_deferral_does_not_clear_a_lens_critical(self, run):
        """The counterweight, so the exclusion above is not a hole.

        `low_priority`, `medium_budget` and `cant_reproduce` are discretionary
        acts. Refusing them is what the conjunct is for — the same scope
        `all_critical_resolved` carries, and the same test that guards it.
        """
        for index, reason in enumerate(
                ("low_priority", "medium_budget", "cant_reproduce"), start=1):
            finding = f"BH-{index:03d}"
            run.file(finding, severity="CRITICAL", perspective=LENS)
            run.defer(finding, reason=reason)
            assert _answer(run, LENS_CRITICAL, LENS) == "false", (
                f"a CRITICAL deferred {reason} satisfied the lens conjunct "
                "that says resolved"
            )
            run.resolve(finding)
        assert _answer(run, LENS_CRITICAL, LENS) == "true"


# ── Two iterations, each a clean sweep of its own ────────────────────────────


#: The conjunct that counts them.
LENS_SWEPT = "lens_swept_clean_twice"


class TestAnIterationIsACleanSweep:
    """RULED (Jon, 2026-12-24): an iteration is clean by the line `converge`
    draws, and nothing waits on a clock.

    Two `iteration_complete` rows a second apart passed after a sleep, and two
    sweeps half an hour apart still had to wait. In tqdm run 2 the second sweep
    of ten lenses was never recorded.
    """

    @staticmethod
    def _sweep(run, lens=LENS):
        run.sah("event", "lens_sweep_started", "--field", "project=t", "--field", "run=1",
                "--field", "auditor=holtz", "--field", f"perspective={lens}",
                "--field", "sweep_type=full")

    @staticmethod
    def _iterate(run, lens=LENS):
        run.sah("event", "iteration_complete", "--field", "project=t", "--field", "run=1",
                "--field", "auditor=holtz", "--field", "phase=fix_loop", "--field", "step=14",
                "--field", f"perspective={lens}", "--field", "items_resolved=0",
                "--field", "items_remaining=0", "--field", "test_count=1",
                "--field", "tests_passed=true")

    def _met(self, run) -> bool:
        """The named query's answer, which the completion gate has to share."""
        answer = _answer(run, LENS_SWEPT, LENS)
        assert _blocked_on(_lens_gate(run), LENS_SWEPT) is (answer == "false")
        return answer == "true"

    def test_two_records_of_one_sweep_do_not_meet_the_iteration_spacing(self, run):
        self._sweep(run)
        self._iterate(run)
        self._iterate(run)
        assert not self._met(run)

    def test_two_sweeps_meet_it_with_no_wait(self, run):
        for _ in range(2):
            self._sweep(run)
            self._iterate(run)
        assert self._met(run)
        assert "elapsed" not in _lens_gate(run)

    def test_two_sweeps_and_one_record_do_not(self, run):
        self._sweep(run)
        self._sweep(run)
        self._iterate(run)
        assert not self._met(run)

    def test_another_lenss_sweep_is_not_this_ones(self, run):
        self._sweep(run)
        self._iterate(run)
        self._sweep(run, OTHER)
        self._iterate(run)
        self._iterate(run, OTHER)
        assert not self._met(run)

    @pytest.mark.parametrize("severity", ["CRITICAL", "HIGH"])
    def test_an_iteration_over_an_open_one_counts_once_it_is_recorded_again(self, run, severity):
        self._sweep(run)
        self._iterate(run)
        self._sweep(run)
        run.file("BH-001", severity=severity, perspective=LENS)
        self._iterate(run)
        assert not self._met(run)
        run.resolve("BH-001")
        assert not self._met(run), "it was open when the iteration was recorded"
        self._iterate(run)
        assert self._met(run)

    @pytest.mark.parametrize("severity,reachability,lens", [
        ("MEDIUM", "user_reachable", LENS),
        ("LOW", "user_reachable", LENS),
        ("HIGH", "fault_injected", LENS),
        ("CRITICAL", "user_reachable", OTHER),
    ])
    def test_what_converges_line_lets_past_does_not_dirty_it(
        self, run, severity, reachability, lens
    ):
        run.file("BH-001", severity=severity, reachability=reachability, perspective=lens)
        for _ in range(2):
            self._sweep(run)
            self._iterate(run)
        assert self._met(run)

    def test_the_grade_that_counts_is_the_one_it_had_at_the_time(self, run):
        """Filed HIGH and corrected to MEDIUM is a MEDIUM. Filed after both
        iterations, a CRITICAL is the other conjunct's to refuse."""
        run.file("BH-001", severity="HIGH", perspective=LENS)
        run.file("BH-001", severity="MEDIUM", perspective=LENS)
        for _ in range(2):
            self._sweep(run)
            self._iterate(run)
        run.file("BH-002", severity="CRITICAL", perspective=LENS)
        assert self._met(run)
        assert _blocked_on(_lens_gate(run), LENS_CRITICAL)

    @pytest.mark.parametrize("severity,reason,clean", [
        ("HIGH", "cant_reproduce", True),
        ("CRITICAL", "cant_reproduce", False),
    ])
    def test_a_deferral_closes_what_it_closes_at_converge(self, run, severity, reason, clean):
        run.file("BH-001", severity=severity, perspective=LENS)
        run.defer("BH-001", reason=reason)
        for _ in range(2):
            self._sweep(run)
            self._iterate(run)
        assert self._met(run) is clean


# ── The command that completes a lens is the one that asks the gates ──────────


def _completions(run) -> list[str]:
    rows = json.loads(run.sah(
        "query", "SELECT member FROM events WHERE type='set_member_complete'",
        "--format", "json").stdout or "[]")
    return [row["member"] for row in rows]


class TestCompletingALensRunsItsGates:
    """tqdm run 2 completed all 13 lenses with a command that evaluated no
    gate (postmortem F1). `set complete` takes the transition that carries them,
    and the row cannot be written by hand."""

    def test_set_complete_refuses_a_lens_outside_the_fix_loop(self, run):
        """A run in recon has swept nothing."""
        run.sah("ledger", "create", "--from", "run", "2", "--activate")
        run.sah("transition", "run_start")

        refused = run.sah("set", "complete", "perspective", LENS, check=False)

        said = refused.stdout + refused.stderr
        assert refused.returncode != 0, f"a lens was completed from recon:\n{said}"
        assert "from state 'recon'" in said, (
            f"refused, but not because of where the run is:\n{said}"
        )
        assert _completions(run) == []

    def test_every_taught_command_runs_the_gates(self, run):
        """Each spelling the skill files teach, on a run in the fix loop that
        has met none of the lens gates."""
        taught = _taught_completions()
        assert taught, "no skill file teaches how to complete a lens"
        for where, args in taught:
            refused = run.sah(*args, check=False)
            said = refused.stdout + refused.stderr
            assert refused.returncode != 0, f"{where} completed a lens ungated:\n{said}"
            assert LENS_SWEPT in said, (
                f"{where} was refused, but not by the lens gates:\n{said}"
            )
        assert _completions(run) == []

    def test_the_completion_row_cannot_be_written_by_hand(self, run):
        refused = run.sah(
            "event", "set_member_complete", "--field", "set=perspective",
            "--field", f"member={LENS}", "--field", "project=t", "--field", "run=1",
            "--field", "auditor=holtz", "--field", "phase=fix_loop",
            "--field", "step=14", check=False,
        )
        assert refused.returncode != 0, refused.stdout + refused.stderr
        assert _completions(run) == []


# ── From one lens to the next ─────────────────────────────────────────────────


def _args(text: str, lens: str = LENS) -> list[str]:
    """A taught command as arguments, with the placeholders filled in."""
    text = re.sub(r"\s+#.*$", "", text)
    text = text.replace('--config-dir "$CLAUDE_PLUGIN_ROOT/enforcement"', "")
    for spelling, value in (
        ("<name>", lens), ("{lens}", lens), ("{type}", "full"), ("run=N", "run=1"),
        ("<project>", "t"),
        ("{resolved}", "0"), ("{remaining}", "0"), ("{tests}", "1"),
    ):
        text = text.replace(spelling, value)
    assert not re.search(r"[<>{}]", text), f"an unfilled placeholder: {text}"
    words = text.split()
    assert words[0] == "sahjhan", text
    return words[1:]


def _spans(path: str) -> list[tc.CommandSpan]:
    return tc.command_spans(os.path.join(REPO_ROOT, path))


def _taught_completions() -> list[tuple[str, list[str]]]:
    return [
        (f"{span.source}:{span.line}", _args(span.text))
        for path in tc.markdown_files() for span in _spans(path)
        if re.search(r"\bset complete perspective\s+\S", span.text)
    ]


FIX_LOOP_DOC = "skills/holtz/references/phase-fix-loop.md"
CONVERGENCE_DOC = "skills/holtz/references/phase-convergence.md"

#: What a lens after the first goes through, in the order it is run.
CYCLE = (
    "event lens_sweep_started", "transition fix_loop_start", "transition resume",
    "event iteration_complete", "set complete perspective", "transition lens_rotate",
)


def _step_14_cycle() -> dict[str, str]:
    """Each command of the cycle as Step 14 spells it, in the order it does."""
    with open(os.path.join(REPO_ROOT, FIX_LOOP_DOC), encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    start = next(i for i, ln in enumerate(lines, 1) if ln.startswith("### Step 14"))
    found: dict[str, str] = {}
    for span in _spans(FIX_LOOP_DOC):
        if span.line < start:
            continue
        for name in CYCLE:
            if name in span.text and name not in found:
                found[name] = span.text
    return found


def _drop_gates(transitions: str, command: str, *needles: str) -> str:
    """Remove a transition's gates that hold one of ``needles``, each once."""
    start = transitions.index(f'command = "{command}"')
    opened = transitions.index("gates = [\n", start) + len("gates = [\n")
    closed = transitions.index("\n]\n", opened)
    lines = transitions[opened:closed].splitlines()
    for needle in needles:
        hits = [ln for ln in lines if needle in ln and not ln.lstrip().startswith("#")]
        assert len(hits) == 1, f"{command}: {len(hits)} gates hold {needle!r}"
        lines.remove(hits[0])
    return transitions[:opened] + "\n".join(lines) + transitions[closed:]


@pytest.fixture
def rotation(tmp_path, tmp_path_factory):
    """A run in the fix loop, past the merge, on the shipped gates less those
    only a hook can meet: the quiz, the recorded suite, the linter, and the
    `/clear` that `resume` asks for."""
    from _resolve import ensure_sahjhan

    binary = ensure_sahjhan()
    if not binary:
        pytest.skip("sahjhan binary not available")
    config = make_seeded_plugin(tmp_path_factory.mktemp("plugin")) / "enforcement"
    path = config / "transitions.toml"
    text = _drop_gates(
        path.read_text(encoding="utf-8"), COMPLETION,
        "quiz_answered", "quiz_posed", "verify_suite.py", "run_lint.py",
    )
    path.write_text(_drop_gates(text, "resume", "context_reset"), encoding="utf-8")

    def sah(*args, check=True):
        result = subprocess.run(
            [binary, "--config-dir", str(config), *args],
            cwd=tmp_path, capture_output=True, text=True, timeout=60,
        )
        if check:
            assert result.returncode == 0, f"{args}\n{result.stdout}\n{result.stderr}"
        return result

    sah("init")
    sah("ledger", "create", "--from", "run", "1", "--activate")
    sah("transition", "run_start")
    sah(*seed("merge_done"))
    sah("event", "reference_read", "--field", "project=t", "--field", "run=1",
        "--field", "auditor=holtz", "--field", "path=step-10-fix-loop.md")
    sah("transition", "fix_loop_start")
    sah("transition", "resume")
    return sah


def _state(sah) -> str:
    return json.loads(sah("--json", "status").stdout)["data"]["state"]


class TestTheTaughtRouteBetweenLenses:

    def test_step_14_teaches_the_cycle_in_the_order_it_is_run(self):
        assert list(_step_14_cycle()) == list(CYCLE)

    def test_it_walks_all_thirteen_lenses_and_on_to_convergence(self, rotation):
        """Step 14's own commands, in its order, once per lens; then the first
        command of Step 15."""
        with open(os.path.join(CONFIG_DIR, "protocol.toml"), "rb") as fh:
            lenses = tomllib.load(fh)["sets"]["perspective"]["values"]
        cycle = _step_14_cycle()
        assert len(cycle) == len(CYCLE), f"Step 14 teaches only {list(cycle)}"

        for number, lens in enumerate(lenses, 1):
            assert _state(rotation) == ("fix_loop" if number == 1 else "audit")
            for name in CYCLE:
                if number == 1 and name in ("transition fix_loop_start", "transition resume"):
                    continue  # the first lens is swept in the fix loop
                if number == len(lenses) and name == "transition lens_rotate":
                    continue  # nothing to rotate to
                rotation(*_args(cycle[name], lens))
                if name == "event iteration_complete":  # two per lens, a sweep each
                    rotation(*_args(cycle["event lens_sweep_started"], lens))
                    rotation(*_args(cycle[name], lens))
                if name == "transition resume":
                    assert _state(rotation) == "fix_loop"

        assert _state(rotation) == "perspective_clean"
        onward = [s.text for s in _spans(CONVERGENCE_DOC) if "transition all_perspectives" in s.text]
        rotation(*_args(onward[0]))
        assert _state(rotation) == "all_perspectives_clean"

    def test_a_run_in_audit_after_a_rotation_is_not_sent_to_restart_the_audit(self):
        """`lens_rotate` leaves the run in `audit`, the state the first audit
        pass is in. The file for that pass begins by dispatching Justine."""
        with open(os.path.join(REPO_ROOT, "skills/holtz/references/phase-audit.md"),
                  encoding="utf-8") as fh:
            before_step_5 = fh.read().split("### Step 5", 1)[0]
        assert "set status perspective" in before_step_5, (
            "phase-audit.md starts the audit without asking whether a lens is complete"
        )
        assert "Step 14" in before_step_5 and "phase-fix-loop.md" in before_step_5


# ── Non-vacuity ──────────────────────────────────────────────────────────────


class TestNonVacuity:
    """V7. Restore the run-wide gate in a derived config; the two scenarios
    this unit exists to unblock must block again.

    A derived copy of `enforcement/` rather than a hand-written config: a
    pasted one cannot drift-fail, and the point is to re-run the *shipped*
    gates with one line put back.
    """

    @staticmethod
    def _run_with_the_run_wide_gate(run, tmp_path):
        """A second run, made under the derived config it is then read by."""
        derived = str(tmp_path / "run-wide-config")
        shutil.copytree(run.d["config_dir"], derived)
        path = os.path.join(derived, "transitions.toml")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        anchor = f'command = "{COMPLETION}"\nargs = ["current_perspective"]\ngates = [\n'
        assert anchor in text, "the transition's declaration changed shape"
        text = text.replace(
            anchor,
            anchor + '    { type = "query", query = "all_findings_closed", expect = "0" },\n',
            1,
        )
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return _Run({**run.d, "config_dir": derived}, run_number=2)

    def test_the_run_wide_gate_blocks_on_another_lenss_medium(self, run, tmp_path):
        """V3's scenario, under the gate this unit removes."""
        filing = {"severity": "MEDIUM", "perspective": OTHER}
        run.file("BH-001", **filing)
        assert not _blocked_on(_lens_gate(run), LENS_CRITICAL), (
            "the shipped config blocks too, so the derived one proves nothing"
        )

        restored = self._run_with_the_run_wide_gate(run, tmp_path)
        restored.file("BH-001", **filing)
        out = _lens_gate(restored)
        assert _blocked_on(out, "all_findings_closed"), (
            "restoring the run-wide gate did not block on another lens's open "
            f"MEDIUM — V3 is not discriminating:\n{out}"
        )

    def test_the_run_wide_gate_blocks_on_a_fault_injected_high(self, run, tmp_path):
        """V5's scenario, under the gate this unit removes."""
        filing = {
            "severity": "HIGH", "reachability": "fault_injected", "perspective": LENS,
        }
        run.file("BH-001", **filing)
        assert not _blocked_on(_lens_gate(run), LENS_HIGH), (
            "the shipped config blocks too, so the derived one proves nothing"
        )

        restored = self._run_with_the_run_wide_gate(run, tmp_path)
        restored.file("BH-001", **filing)
        out = _lens_gate(restored)
        assert _blocked_on(out, "all_findings_closed"), out


# ── The run-wide query is gone from this transition ──────────────────────────


def test_all_findings_closed_no_longer_gates_lens_completion():
    """The mirror of `test_all_findings_closed_no_longer_gates_converge`.

    P0.1 removed this query from `converge` and left it here, where a run meets
    it thirteen times. A test on each door is what stops it moving again.
    """
    try:
        import tomllib  # noqa: PLC0415
    except ModuleNotFoundError:  # pragma: no cover - 3.10 and below
        import tomli as tomllib  # type: ignore[no-redef]  # noqa: PLC0415
    with open(os.path.join(CONFIG_DIR, "transitions.toml"), "rb") as fh:
        transitions = tomllib.load(fh)["transitions"]
    completion = next(t for t in transitions if t["command"] == COMPLETION)
    assert "all_findings_closed" not in {
        gate.get("query") for gate in completion["gates"]
    }
