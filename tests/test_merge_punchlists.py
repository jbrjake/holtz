"""P4.1: `merge_punchlists.py` — the merge is a script, not a subagent's prose.

It ran 36.7 minutes as a Sonnet subagent hand-writing throwaway `python3 -c`
scripts over 354 Holtz findings and 33 of Justine's. The script does what is a
comparison of two records. The agent keeps two readings of two texts: which
pairs at one place are one bug, and which contradiction candidates hold.

The tests are organised around the parts a green suite would not notice:

* **A location never joins two findings.** Joining drops Justine's copy, and two
  bugs can share a line and a category. In tqdm run 2 that lost BJ-054, a HIGH.
* **A name drops a finding, so a name is checked.** A pair the script did not
  list, or one of hers given to two of his, is refused before anything is filed.
* **A severity disagreement is an Agreement.** The protocol says so twice and
  says explicitly it is *not* double-counted. Two counts that must agree.
* **The wider reach survives a join.** Her proof that a user can reach a bug is
  carried onto his finding, or stays on hers when his is already closed.
* **Every place counts.** A location is a list, a range or prose; reading its
  first line hides the twin.
* **Contradictions are candidates, never verdicts.** The script may not resolve
  one; if it ever does, the clause's residual agent job has been deleted.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_DIR = os.path.join(REPO_ROOT, "enforcement")
HOOKS_DIR = os.path.join(REPO_ROOT, "enforcement", "hooks")
SCRIPTS_DIR = os.path.join(REPO_ROOT, "enforcement", "scripts")
SKILL_SCRIPTS = os.path.join(REPO_ROOT, "skills", "holtz", "scripts")
sys.path.insert(0, SKILL_SCRIPTS)
sys.path.insert(0, SCRIPTS_DIR)
sys.path.insert(0, HOOKS_DIR)

import merge_punchlists as mp  # noqa: E402
import validate_merge_report  # noqa: E402

import validate_punchlist as vp  # noqa: E402

# One well-formed item, parameterised by the lens it states.
_ITEM_TEMPLATE = """\
### BJ-{num:03d}: Item {num}
**Severity:** LOW
**Category:** bug/logic
**Location:** `mod{num}.py:1`
**Status:** OPEN
**Lens:** {lens}

**Problem:** Something is wrong in a way that takes a full sentence to say.

**Evidence:** The evidence, also long enough to satisfy the length check.

**Discovery Chain:** read it -> saw it -> concluded it

**Acceptance Criteria:**
- [ ] fixed

**Validation Command:**
```bash
pytest
```
"""

_COMMON = ["--field", "project=t", "--field", "run=1", "--field", "auditor=holtz",
           "--field", "phase=audit", "--field", "step=8"]


def _binary():
    from _resolve import ensure_sahjhan  # noqa: PLC0415

    binary = ensure_sahjhan()
    if not binary:
        pytest.skip("sahjhan binary not available")
    return binary


def _named_query(name):
    """A predicate read from `protocol.toml`, never restated here.

    Asserting a consequence through the query the production code actually
    runs is what makes the assertion follow a config edit instead of drifting
    from one.
    """
    try:
        import tomllib  # noqa: PLC0415
    except ModuleNotFoundError:  # pragma: no cover - 3.10 and below
        import tomli as tomllib  # type: ignore[no-redef]  # noqa: PLC0415
    with open(os.path.join(CONFIG_DIR, "protocol.toml"), "rb") as fh:
        queries = tomllib.load(fh)["queries"]
    assert name in queries, f"protocol.toml has no [queries.{name}]"
    return queries[name]["sql"]


def _flat(row):
    """One ledger row as a single mapping.

    `sahjhan query --format jsonl` puts declared fields under `fields` and the
    envelope at the top level, and which keys land where has moved between
    versions. Flattening once here is what lets a test compare two filings
    field by field instead of naming the fields it happens to remember.
    """
    return {**row.get("fields", {}), **{k: v for k, v in row.items() if k != "fields"}}


#: The envelope keys `_declared` must never let into a field comparison. `prev`
#: is the hash-chain link, so it differs between *any* two events by
#: construction — including two that carry identical fields.
_ENVELOPE = ("seq", "ts", "timestamp", "hash", "prev", "prev_hash", "type")


def _declared(row):
    """Just the event's own fields — the envelope dropped, by name.

    Used where a test compares two filings of one finding. `prev` alone would
    make every such comparison fail for a reason that says nothing about the
    merge, and adding it to a test-local ignore list would hide the next
    envelope key that shows up. The guard below is what stops this returning
    an empty mapping and passing vacuously.
    """
    fields = {k: v for k, v in _flat(row).items() if k not in _ENVELOPE}
    assert {"id", "severity", "reachability"} <= set(fields), (
        f"the row shape changed — this comparison would be vacuous: {fields}"
    )
    return fields


def holtz(finding_id, severity="HIGH", category="bug/logic", location="a.py:10",
          description="x", reachability="user_reachable"):
    return mp.Finding(id=finding_id, severity=severity, category=category,
                      location=location, description=description,
                      reachability=reachability)


def justine(finding_id, severity="HIGH", category="bug/logic", location="a.py:10",
            description="x", reachability="user_reachable"):
    return mp.Finding(id=finding_id, severity=severity, category=category,
                      location=location, description=description,
                      reachability=reachability)


# ── Location ─────────────────────────────────────────────────────────────────


class TestLocation:
    """`location` is free text; matching needs a path, a line and a symbol."""

    def test_a_backticked_file_and_line(self):
        assert mp.parse_location("`app/routes/auth.py:47`") == mp.Location(
            "app/routes/auth.py", 47, None)

    def test_a_bare_file_and_line(self):
        assert mp.parse_location("README.md:34") == mp.Location("README.md", 34, None)

    def test_a_file_with_no_line(self):
        assert mp.parse_location("app/db/queries.py") == mp.Location(
            "app/db/queries.py", None, None)

    def test_a_parenthesised_function(self):
        """`merge-examples.md:119`'s own spelling."""
        assert mp.parse_location("`app/models/order.py:88` (function `save_order`)") == \
            mp.Location("app/models/order.py", 88, "save_order")

    def test_a_symbol_with_no_line(self):
        assert mp.parse_location("app/models/order.py (class OrderStore)") == \
            mp.Location("app/models/order.py", None, "OrderStore")

    def test_a_line_range_keeps_its_start(self):
        assert mp.parse_location("std.py:736-740") == mp.Location("std.py", 736, None)


# ── Every place ──────────────────────────────────────────────────────────────


def _spans(raw):
    return [(p.path, p.start, p.end) for p in mp.parse_places(raw)]


class TestPlaces:
    """A `location` can name several places. The spellings are ones runs wrote."""

    def test_two_files_joined_by_and(self):
        """BJ-063, the one CRITICAL of tqdm run 2 whose twin the merge missed."""
        assert _spans("`tests/tests_utils.py:39` and `tests/tests_utils.py:51`") == [
            ("tests/tests_utils.py", 39, 39), ("tests/tests_utils.py", 51, 51)]

    def test_a_location_list_of_lines_and_ranges(self):
        assert _spans("tqdm/cli.py:115,218-219") == [
            ("tqdm/cli.py", 115, 115), ("tqdm/cli.py", 218, 219)]
        assert _spans("std.py:10, 20") == [("std.py", 10, 10), ("std.py", 20, 20)]
        assert _spans("README.rst:961-965 and 976-980") == [
            ("README.rst", 961, 965), ("README.rst", 976, 980)]

    def test_several_files_in_one_list(self):
        assert _spans("tests/a.py:1111-1118,1347;tests/conftest.py:11-15") == [
            ("tests/a.py", 1111, 1118), ("tests/a.py", 1347, 1347),
            ("tests/conftest.py", 11, 15)]
        assert _spans("tqdm/rich.py:111,tqdm/gui.py:102") == [
            ("tqdm/rich.py", 111, 111), ("tqdm/gui.py", 102, 102)]

    def test_a_comment_between_lines_of_one_file(self):
        """Nested parentheses too: runs quote code in the comment."""
        assert _spans("std.py:1520-1523 (f: self._dt = g(lambda: (1, 2))), 1487 (update)") == [
            ("std.py", 1520, 1523), ("std.py", 1487, 1487)]

    def test_a_line_only_a_comment_names_belongs_to_no_file(self):
        assert _spans("`tests/s.py:110-149` (same in `test_multi`, line 181)") == [
            ("tests/s.py", 110, 149)]

    def test_a_path_and_line_inside_a_comment_is_a_place(self):
        assert _spans("`tests/p.py:86-89` (guarded code `tqdm/std.py:863-878`, `933`)") == [
            ("tests/p.py", 86, 89), ("tqdm/std.py", 863, 878), ("tqdm/std.py", 933, 933)]

    def test_code_in_a_comment_is_not_a_file(self):
        assert _spans("tqdm/_monitor.py:38-39 (atexit.register(self.exit))") == [
            ("tqdm/_monitor.py", 38, 39)]

    def test_a_file_whose_name_starts_with_digits_is_not_a_line(self):
        assert _spans("a.py:10, 2048.py:3") == [("a.py", 10, 10), ("2048.py", 3, 3)]

    def test_a_symbol_belongs_to_the_file_it_follows(self):
        places = mp.parse_places("`a.py:88` (function `save`), `b.py` (class Store)")
        assert [(p.path, p.symbol) for p in places] == [("a.py", "save"), ("b.py", "Store")]

    @pytest.mark.parametrize("raw", ["Makefile", "enforcement/hooks/", "every test file"])
    def test_text_with_no_line_or_extension_is_one_place(self, raw):
        assert _spans(raw) == [(raw, None, None)]

    @pytest.mark.parametrize("raw", ["", "   ", ":88"])
    def test_nothing_is_no_place(self, raw):
        assert mp.parse_places(raw) == []

    def test_parse_location_is_the_first_place(self):
        """`hardening_batch.module_of` takes one path, and it must be a path."""
        assert mp.parse_location("`t/u.py:39` and `v/w.py:51`") == mp.Location("t/u.py", 39, None)


# ── Same place ───────────────────────────────────────────────────────────────

# Locations from tqdm run 2 (`runs/1/ledger.jsonl` and Justine's archived
# punchlist). Each pair is one bug by a later reader: the run joined it, at the
# merge or by hand in the fix loop.
_TWINS_AT_ONE_PLACE = {
    "BH-006/BJ-063": ("tests/tests_utils.py:37",
                      "`tests/tests_utils.py:39` and `tests/tests_utils.py:51`"),
    "BH-004/BJ-001": ("tqdm/utils.py:91-92", "`tqdm/utils.py:91-97`"),
    "BH-004/BJ-084": ("tqdm/utils.py:91-92",
                      "`tests/tests_utils.py:8-51` (all envwrap tests); guarded code "
                      "`tqdm/utils.py:91-92`, applied at `tqdm/std.py:952`"),
    "BH-005/BJ-002": ("tqdm/utils.py:92", "`tqdm/utils.py:73-98`"),
    "BH-144/BJ-022": ("tqdm/cli.py:115,218-219", "`tqdm/cli.py:218-219`"),
    "BH-276/BJ-034": ("tqdm/contrib/telegram.py:44,70", "`tqdm/contrib/telegram.py:69-71`"),
    "BH-185/BJ-012": ("tqdm/contrib/logging.py:82-96", "`tqdm/contrib/logging.py:82,95-96`"),
    "BH-298/BJ-045": ("tqdm/rich.py:111,tqdm/notebook.py:281,tqdm/gui.py:102,tqdm/tk.py:119",
                      "`tqdm/notebook.py:281`"),
    "BH-089/BJ-090": ("tests/tests_asyncio.py:97-111", "`tests/tests_asyncio.py:106-120`"),
    "BH-295/BJ-058": ("tqdm/keras.py:55-95", "`tqdm/keras.py:96`"),
    "BH-073/BJ-094": ("tests/tests_tqdm.py:1111-1118,1709-1721,1347,1365;tests/conftest.py:11-15",
                      "`tests/tests_tqdm.py:1111-1118`"),
    "BH-224/BJ-023": ("tqdm/asyncio.py:70-81", "`tqdm/asyncio.py:70-81`"),
}

# Two bugs each, at one place, in one category. Nothing in a location tells
# these from the twins above.
_NEIGHBOURS_AT_ONE_PLACE = {
    "BH-108/BJ-024": ("tqdm/std.py:663-677", "`tqdm/std.py:663-677,1090-1098`"),
    "BH-210/BJ-054": ("tqdm/rich.py:28-44", "`tqdm/rich.py:32`"),
    "BH-110/BJ-004": ("tqdm/std.py:878", "`tqdm/std.py:863-878`"),
}


class TestSamePlace:
    """`merge-protocol.md`, "Same Place". It decides what the agent reads."""

    @pytest.mark.parametrize("name", [*_TWINS_AT_ONE_PLACE, *_NEIGHBOURS_AT_ONE_PLACE])
    def test_a_pair_from_the_run_is_offered(self, name):
        his, hers = {**_TWINS_AT_ONE_PLACE, **_NEIGHBOURS_AT_ONE_PLACE}[name]
        assert mp.same_place(holtz("BH-001", location=his), justine("BJ-001", location=hers))

    def test_a_different_file_is_not_the_same_place(self):
        assert not mp.same_place(holtz("BH-001", location="a.py:10"),
                                 justine("BJ-001", location="b.py:10"))

    def test_a_different_category_is_still_the_same_place(self):
        """A bug and its missing test are often filed under two categories."""
        assert mp.same_place(holtz("BH-001", category="bug/logic"),
                             justine("BJ-001", category="test/missing"))

    @pytest.mark.parametrize("his,hers,near", [
        ("a.py:47", "a.py:52", True),
        ("a.py:47", "a.py:53", False),
        ("a.py:53", "a.py:47", False),
        ("a.py:10-20", "a.py:25-30", True),
        ("a.py:10-20", "a.py:26-30", False),
        ("a.py:26-30", "a.py:10-20", False),
        ("a.py:10-90", "a.py:50", True),
        ("a.py:10, 200", "a.py:100", False),
    ])
    def test_five_lines_apart_is_near_and_six_is_not(self, his, hers, near):
        """Measured between the nearest edges of the two ranges."""
        assert mp.same_place(holtz("BH-001", location=his),
                             justine("BJ-001", location=hers)) is near

    def test_an_exact_symbol_match_needs_no_near_lines(self):
        assert mp.same_place(holtz("BH-001", location="a.py:88 (function save_order)"),
                             justine("BJ-001", location="a.py:140 (function save_order)"))

    def test_a_different_symbol_is_not_the_same_place(self):
        assert not mp.same_place(holtz("BH-001", location="a.py (function save_order)"),
                                 justine("BJ-001", location="a.py (function load_order)"))

    def test_two_files_with_no_line_or_symbol_are_the_same_place(self):
        assert mp.same_place(holtz("BH-001", location="a.py"),
                             justine("BJ-001", location="a.py"))

    def test_a_whole_file_and_a_line_in_it_are_not(self):
        assert not mp.same_place(holtz("BH-001", location="a.py"),
                                 justine("BJ-001", location="a.py:10"))

    @pytest.mark.parametrize("lines,inside", [
        ("5", True), ("1-3", True), ("6-9", True), ("1-2", False), ("8", False),
    ])
    def test_lines_and_a_symbol_meet_inside_its_body(self, tmp_path, lines, inside):
        (tmp_path / "a.py").write_text(
            "import os\n"
            "\n"
            "def save_order(x):\n"
            "    a = 1\n"
            "    b = 2\n"
            "    return a + b\n"
            "\n"
            "def other():\n"
            "    pass\n",
            encoding="utf-8",
        )
        assert mp.same_place(holtz("BH-001", location=f"a.py:{lines}"),
                             justine("BJ-001", location="a.py (function save_order)"),
                             cwd=str(tmp_path)) is inside


# ── What the agent names ─────────────────────────────────────────────────────


class TestNamedPairs:
    """`--same` drops a finding per name, so a name is checked first."""

    def _pairs(self):
        his = [holtz("BH-001"), holtz("BH-002")]
        hers = [justine("BJ-001"), justine("BJ-002")]
        return mp.same_place_pairs(his, hers)

    def test_a_listed_pair_is_taken(self):
        same, problems = mp.named_pairs(["BH-002:BJ-001"], self._pairs())
        assert [(h.id, j.id) for h, j in same] == [("BH-002", "BJ-001")]
        assert problems == []

    @pytest.mark.parametrize("name", ["BH-001:BJ-009", "BJ-001:BH-001", "BH-001", "none"])
    def test_a_name_the_file_does_not_list_is_refused(self, name):
        same, problems = mp.named_pairs([name], self._pairs())
        assert same == []
        assert problems == [f"{name}: not a pair the pairs file lists"]

    def test_one_of_hers_cannot_repeat_two_of_his(self):
        _, problems = mp.named_pairs(["BH-001:BJ-001", "BH-002:BJ-001"], self._pairs())
        assert problems == ["BH-002:BJ-001: BJ-001 is already named with BH-001"]

    def test_several_of_hers_can_repeat_one_of_his(self):
        """BH-004 was both BJ-001 and BJ-084 in tqdm run 2."""
        same, problems = mp.named_pairs(["BH-001:BJ-001", "BH-001:BJ-002"], self._pairs())
        assert len(same) == 2 and problems == []

    def test_a_name_given_twice_is_one_name(self):
        same, problems = mp.named_pairs(["BH-001:BJ-001"] * 2, self._pairs())
        assert len(same) == 1 and problems == []


class TestPairsFile:

    def test_each_finding_is_written_out_once(self):
        pairs = mp.same_place_pairs(
            [holtz("BH-001", description="his one"), holtz("BH-002", description="his two")],
            [justine("BJ-001", description="her text")])
        text = mp.render_pairs(pairs)
        assert [text.count(x) for x in ("his one", "his two", "her text")] == [1, 1, 1]
        assert "Written out under BH-001." in text.split("## BH-002")[1]

    def test_a_heading_carries_what_the_reader_compares(self):
        text = mp.render_pairs(mp.same_place_pairs([holtz("BH-001")], [justine("BJ-001")]))
        assert "## BH-001 — a.py:10 (bug/logic, HIGH, user_reachable)" in text
        assert "### BJ-001 — a.py:10 (bug/logic, HIGH, user_reachable)" in text


# ── Classification ───────────────────────────────────────────────────────────


def _classify(his, hers, *names):
    same, problems = mp.named_pairs(list(names), mp.same_place_pairs(his, hers))
    assert problems == []
    return mp.classify(his, hers, same)


class TestClassification:

    def test_a_named_pair_is_an_agreement(self):
        result = _classify([holtz("BH-001")], [justine("BJ-001")], "BH-001:BJ-001")
        assert [(h.id, j.id) for h, j in result.agreements] == [("BH-001", "BJ-001")]
        assert result.holtz_only == [] and result.justine_only == []

    def test_a_pair_nobody_names_is_two_findings(self):
        """The same place, line, category and severity, and still not joined."""
        result = _classify([holtz("BH-001")], [justine("BJ-001")])
        assert result.agreements == []
        assert [f.id for f in result.holtz_only] == ["BH-001"]
        assert [f.id for f in result.justine_only] == ["BJ-001"]

    def test_a_severity_disagreement_is_also_an_agreement(self):
        """`merge-protocol.md`: counted in the Agreement total, listed
        separately, never double-counted. Two numbers that must agree."""
        result = _classify([holtz("BH-001", severity="CRITICAL")],
                           [justine("BJ-001", severity="HIGH")], "BH-001:BJ-001")
        assert len(result.agreements) == 1
        assert [(h.id, j.id) for h, j in result.severity_disagreements] == \
            [("BH-001", "BJ-001")]
        assert result.holtz_only == [] and result.justine_only == []

    @pytest.mark.parametrize("his,hers", [
        ("fault_injected", "user_reachable"), ("user_reachable", "theoretical"),
    ])
    def test_a_reachability_disagreement_is_also_an_agreement(self, his, hers):
        result = _classify([holtz("BH-001", reachability=his)],
                           [justine("BJ-001", reachability=hers)], "BH-001:BJ-001")
        assert len(result.agreements) == 1
        assert [(h.id, j.id) for h, j in result.reachability_disagreements] == \
            [("BH-001", "BJ-001")]
        assert result.severity_disagreements == [] and result.filed_apart == []

    def test_the_reachability_order_ranks_every_grade_the_ledger_takes(self):
        """A grade missing from the order ranks last and never wins a join."""
        assert sorted(mp.REACHABILITY_ORDER) == sorted(
            vp.read_event_field_pattern("finding", "reachability"))
        assert mp.REACHABILITY_ORDER[0] == "user_reachable"
        assert mp.REACHABILITY_ORDER[-1] == "theoretical"


# ── Contradictions stay the agent's job ──────────────────────────────────────


class TestContradictionCandidates:
    """The one classification the clause keeps for the agent."""

    def test_a_verification_phrase_over_a_shared_file_is_a_candidate(self):
        result = _classify(
            [holtz("BH-009", location="app/client/http.py:23")],
            [justine("BJ-015", location="app/client/http.py:23",
                     description="Verified: timeout=0 is intentional. This is "
                                 "correct behavior for httpx.")],
        )
        assert [f.id for f, _ in result.contradiction_candidates] == ["BJ-015"]

    def test_an_ordinary_finding_is_not_a_candidate(self):
        result = _classify(
            [holtz("BH-009", location="app/client/http.py:23")],
            [justine("BJ-015", location="app/client/http.py:23",
                     description="timeout=0 hangs forever.")],
        )
        assert result.contradiction_candidates == []

    def test_a_verification_phrase_about_an_unshared_file_is_not_a_candidate(self):
        """A candidate is a *disagreement*; nobody disagreed about b.py."""
        result = _classify(
            [holtz("BH-009", location="a.py:23")],
            [justine("BJ-015", location="b.py:23",
                     description="Confirmed this is intentional and correct behavior.")],
        )
        assert result.contradiction_candidates == []

    def test_a_file_named_second_is_a_shared_file(self):
        result = _classify(
            [holtz("BH-009", location="b.py:4")],
            [justine("BJ-015", location="`a.py:23` and `b.py:90`",
                     description="Confirmed this is intentional.")],
        )
        assert [f.id for f, _ in result.contradiction_candidates] == ["BJ-015"]

    def test_the_script_never_resolves_a_candidate(self):
        """A contradiction candidate is still recorded per its own class —
        `merge-protocol.md:40`. Nothing is dropped or deferred by the script."""
        result = _classify(
            [holtz("BH-009", location="a.py:23", category="bug/logic")],
            [justine("BJ-015", location="b.py:99", category="doc/drift",
                     description="Verified this is correct behavior in a.py.")],
        )
        assert [f.id for f in result.justine_only] == ["BJ-015"]


# ── The report ───────────────────────────────────────────────────────────────


class TestReport:

    def _report(self, tmp_path, result):
        path = tmp_path / "MERGE-REPORT.md"
        path.write_text(mp.render_report(result, date="2026-08-25"), encoding="utf-8")
        return path

    def test_the_gate_passes_on_a_rendered_report(self, tmp_path):
        """The report the script writes must satisfy `merge_complete`'s own
        gate — the four sections, each non-empty."""
        result = _classify(
            [holtz("BH-001"), holtz("BH-002", location="z.py:1")],
            [justine("BJ-001"), justine("BJ-002", location="q.py:1")],
            "BH-001:BJ-001",
        )
        assert validate_merge_report.validate(str(self._report(tmp_path, result))) == []

    def test_the_gate_passes_when_nothing_matched(self, tmp_path):
        """An empty section is a gate failure, so the degenerate merge — no
        agreements at all — is the case that has to render a real body."""
        result = _classify([holtz("BH-001", location="a.py:1")],
                           [justine("BJ-001", location="b.py:1")])
        assert validate_merge_report.validate(str(self._report(tmp_path, result))) == []

    def test_the_agreement_total_includes_severity_disagreements(self, tmp_path):
        result = _classify([holtz("BH-001", severity="CRITICAL")],
                           [justine("BJ-001", severity="HIGH")], "BH-001:BJ-001")
        body = mp.render_report(result, date="2026-08-25")
        assert "## Agreement\n1 item" in body

    def test_two_of_hers_repeating_one_of_his_count_him_once(self):
        result = _classify([holtz("BH-001"), holtz("BH-002", location="z.py:1")],
                           [justine("BJ-001"), justine("BJ-002"),
                            justine("BJ-003", location="q.py:1")],
                           "BH-001:BJ-001", "BH-001:BJ-002")
        body = mp.render_report(result, date="2026-08-25", kept_apart=4)
        assert "**Holtz findings:** 2\n**Justine findings:** 3\n**Merged total:** 3\n" in body
        assert "4 other pair(s) at the same place kept as two findings each" in body

    def test_blind_spots_name_the_categories_each_auditor_missed(self, tmp_path):
        result = _classify(
            [holtz("BH-001", location="a.py:1", category="bug/state")],
            [justine("BJ-001", location="README.md:3", category="doc/drift")],
        )
        body = mp.render_report(result, date="2026-08-25")
        holtz_line = next(x for x in body.splitlines() if "Holtz's blind spots" in x)
        justine_line = next(x for x in body.splitlines() if "Justine's blind spots" in x)
        assert "doc/drift" in holtz_line
        assert "bug/state" in justine_line

    def test_candidates_are_listed_for_review_not_decided(self, tmp_path):
        result = _classify(
            [holtz("BH-009", location="a.py:23")],
            [justine("BJ-015", location="a.py:23",
                     description="Confirmed intentional — correct behavior.")],
        )
        body = mp.render_report(result, date="2026-08-25")
        assert "BJ-015" in body.split("## Contradictions")[1]


# ── The impact graph ─────────────────────────────────────────────────────────


class TestGraphMerge:
    """`merge-protocol.md:146`'s five conflict rules, one test each."""

    def test_a_node_only_one_graph_has_is_added(self):
        merged = mp.merge_graphs({"nodes": {}, "edges": []},
                                 {"nodes": {"a": {"id": "a"}}, "edges": []})
        assert merged["nodes"]["a"] == {"id": "a"}

    def test_audit_counts_sum(self):
        merged = mp.merge_graphs(
            {"nodes": {"a": {"id": "a", "audit_count": 3}}, "edges": []},
            {"nodes": {"a": {"id": "a", "audit_count": 2}}, "edges": []},
        )
        assert merged["nodes"]["a"]["audit_count"] == 5

    def test_the_most_recent_audit_timestamp_wins(self):
        merged = mp.merge_graphs(
            {"nodes": {"a": {"id": "a", "last_audited": "2026-03-01"}}, "edges": []},
            {"nodes": {"a": {"id": "a", "last_audited": "2026-08-01"}}, "edges": []},
        )
        assert merged["nodes"]["a"]["last_audited"] == "2026-08-01"

    def test_different_edge_types_between_the_same_nodes_both_survive(self):
        merged = mp.merge_graphs(
            {"nodes": {}, "edges": [{"source": "a", "target": "b", "type": "imports"}]},
            {"nodes": {}, "edges": [{"source": "a", "target": "b", "type": "calls"}]},
        )
        assert {e["type"] for e in merged["edges"]} == {"imports", "calls"}

    def test_the_same_edge_keeps_the_more_recent_metadata(self):
        merged = mp.merge_graphs(
            {"nodes": {}, "edges": [{"source": "a", "target": "b", "type": "imports",
                                     "metadata": {"discovered": "2026-01-01",
                                                  "confidence": "low"}}]},
            {"nodes": {}, "edges": [{"source": "a", "target": "b", "type": "imports",
                                     "metadata": {"discovered": "2026-08-01",
                                                  "confidence": "high"}}]},
        )
        assert len(merged["edges"]) == 1
        assert merged["edges"][0]["metadata"]["confidence"] == "high"

    def test_the_other_auditors_note_is_appended(self):
        merged = mp.merge_graphs(
            {"nodes": {}, "edges": [{"source": "a", "target": "b", "type": "imports",
                                     "metadata": {"discovered": "2026-08-01",
                                                  "note": "canonical"}}]},
            {"nodes": {}, "edges": [{"source": "a", "target": "b", "type": "imports",
                                     "metadata": {"discovered": "2026-01-01",
                                                  "note": "justine saw it too"}}]},
        )
        assert "canonical" in merged["edges"][0]["metadata"]["note"]
        assert "justine saw it too" in merged["edges"][0]["metadata"]["note"]


# ── Reading Justine's punchlist ──────────────────────────────────────────────


_JUSTINE = """# Holtz Punchlist

## Items

### BJ-001: Missing validation
**Severity:** HIGH
**Reachability:** user_reachable
**Category:** bug/security
**Location:** `app/auth.py:47`
**Lens:** security

**Problem:** No email validation.

**Evidence:** grep shows no call.

**Discovery Chain:** a -> b

**Acceptance Criteria:**
- [ ] validated

**Validation Command:**
```bash
pytest
```

### BJ-002: Stale README
**Severity:** LOW
**Category:** doc/drift
**Location:** `README.md:34`

**Problem:** References a removed dependency.

**Discovery Chain:** a -> b

**Acceptance Criteria:**
- [ ] fixed

**Validation Command:**
```bash
pytest
```
"""


def _stated(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, old
    return text.replace(old, new)


# `_JUSTINE` as `validate_punchlist` passes it: both items carry a Status, and
# BJ-002 states a Lens and a Reachability. The end-to-end tests merge this one,
# because the taught order validates her punchlist before the merge reads it.
# `theoretical` is the grade the merge gave BJ-002 unstated, so the rows it
# files are `_JUSTINE`'s with a declared lens on BJ-002.
_JUSTINE_VALIDATED = _stated(
    _stated(_JUSTINE, "**Location:** `app/auth.py:47`\n",
            "**Location:** `app/auth.py:47`\n**Status:** OPEN\n"),
    "**Severity:** LOW\n**Category:** doc/drift\n**Location:** `README.md:34`\n",
    "**Severity:** LOW\n**Reachability:** theoretical\n**Category:** doc/drift\n"
    "**Location:** `README.md:34`\n**Status:** OPEN\n**Lens:** public-contract\n",
)


class TestReadingJustine:

    def test_her_items_parse_into_findings(self, tmp_path):
        path = tmp_path / "PUNCHLIST.md"
        path.write_text(_JUSTINE, encoding="utf-8")
        found = mp.justine_findings(str(path))
        assert [f.id for f in found] == ["BJ-001", "BJ-002"]
        assert found[0].severity == "HIGH"
        assert found[0].category == "bug/security"
        assert found[0].reachability == "user_reachable"

    def test_the_description_carries_problem_evidence_and_chain(self, tmp_path):
        """`merge-protocol.md:51` — the event's description field is all three."""
        path = tmp_path / "PUNCHLIST.md"
        path.write_text(_JUSTINE, encoding="utf-8")
        description = mp.justine_findings(str(path))[0].description
        assert "No email validation" in description
        assert "grep shows no call" in description
        assert "a -> b" in description

    def test_an_unstated_reachability_is_theoretical(self, tmp_path):
        """Its own definition: no path found, reachability unestablished. The
        same answer `migrate_legacy.py` gives a finding that never stated one."""
        path = tmp_path / "PUNCHLIST.md"
        path.write_text(_JUSTINE, encoding="utf-8")
        assert mp.justine_findings(str(path))[1].reachability == "theoretical"

    def test_her_stated_lens_is_carried(self, tmp_path):
        """W06 — the merge re-files the lens she stated, not a default."""
        path = tmp_path / "PUNCHLIST.md"
        path.write_text(_JUSTINE, encoding="utf-8")
        assert mp.justine_findings(str(path))[0].perspective == "security"

    def test_the_fail_safe_is_unreachable_through_the_validated_path(self, tmp_path):
        """V5 — `unspecified` survives in the code and not on the board.

        BJ-002 states no lens, so the merge falls back to it. The same file
        put through `validate_punchlist` is refused for exactly that item, so
        a punchlist that reaches the merge in the taught order cannot carry
        the fallback into the ledger.
        """
        path = tmp_path / "PUNCHLIST.md"
        path.write_text(_JUSTINE, encoding="utf-8")
        assert mp.justine_findings(str(path))[1].perspective == mp.DEFAULT_PERSPECTIVE
        assert mp.DEFAULT_PERSPECTIVE not in vp.read_protocol_set("perspective")

        refused = vp.validate(vp.parse_punchlist(_JUSTINE)).errors
        assert "BJ-002: missing Lens" in refused

    def test_the_end_to_end_board_is_one_the_validator_passes(self):
        """What `TestEndToEnd` merges is what the taught order lets through."""
        assert vp.validate(vp.parse_punchlist(_JUSTINE_VALIDATED)).errors == []

    def test_the_theoretical_default_is_unreachable_through_the_validated_path(
        self, tmp_path,
    ):
        """V7 + V8 (item 26) — the same shape as the lens fallback above, and
        the field where the fallback does more than mislabel.

        `theoretical` is not an inert placeholder: D29 auto-defers on it at
        filing, so an ungraded item is off the board before anyone reads it.
        The default is still right where a grading was genuinely never stated,
        which is why `test_an_unstated_reachability_is_theoretical` stays — but
        the validated path must never produce one.

        **`_JUSTINE`'s BJ-002 is deliberately left ungraded.** It is the
        reproduction, not an oversight: it states neither Lens nor
        Reachability, and this asserts the validator refuses it for both.
        """
        path = tmp_path / "PUNCHLIST.md"
        path.write_text(_JUSTINE, encoding="utf-8")
        assert mp.justine_findings(str(path))[1].reachability == mp.DEFAULT_REACHABILITY

        refused = vp.validate(vp.parse_punchlist(_JUSTINE)).errors
        assert "BJ-002: missing Reachability" in refused, refused

    def test_every_reachability_the_merge_can_write_is_an_enforced_one(self, tmp_path):
        """The field's domain enumerated, not described — V6's shape one field
        over, and it closes at the engine rather than at a declaration.

        Compared as sets, so a grade silently dropping out of the pattern fails
        as loudly as a stray value appearing. `DEFAULT_REACHABILITY` is in the
        domain on purpose: unlike `unspecified`, `theoretical` is a real grade,
        which is exactly why an ungraded item is invisible rather than
        obviously wrong.
        """
        graded = "\n\n".join(
            _ITEM_TEMPLATE.format(num=n, lens="component").replace(
                "**Lens:** component",
                f"**Lens:** component\n**Reachability:** {grade}")
            for n, grade in enumerate(
                vp.read_event_field_pattern("finding", "reachability"), start=1)
        )
        path = tmp_path / "PUNCHLIST.md"
        path.write_text(f"# Holtz Punchlist\n\n## Items\n\n{graded}\n", encoding="utf-8")

        written = {f.reachability for f in mp.justine_findings(str(path))}
        assert written == set(vp.read_event_field_pattern("finding", "reachability"))
        assert mp.DEFAULT_REACHABILITY in written

    def test_every_lens_the_merge_can_write_is_a_declared_one(self, tmp_path):
        """V6 — the field's domain enumerated, not described.

        One item per declared lens through the real parser: whatever the merge
        would record for a validated punchlist is drawn from the set and
        nothing else. Written as a set comparison so a lens that silently
        dropped out would fail as loudly as a stray value appearing.
        """
        lenses = vp.read_protocol_set("perspective")
        assert len(lenses) > 1
        items = "\n".join(
            _ITEM_TEMPLATE.format(num=i + 1, lens=lens)
            for i, lens in enumerate(lenses)
        )
        path = tmp_path / "PUNCHLIST.md"
        path.write_text("# Holtz Punchlist\n\n## Items\n\n" + items, encoding="utf-8")

        written = {f.perspective for f in mp.justine_findings(str(path))}
        assert written == set(lenses)



# ── End to end, against a real ledger ────────────────────────────────────────


class _Board:
    """A git repo with a real ledger, and Holtz findings on it."""

    def __init__(self, root):
        self.binary = _binary()
        self.root = root
        subprocess.run(["git", "init", "-q", root], check=True, capture_output=True)
        subprocess.run(
            [self.binary, "--config-dir", CONFIG_DIR, "init"],
            cwd=root, capture_output=True, text=True, timeout=60, check=True,
        )

    def sah(self, *args, check=True):
        result = subprocess.run(
            [self.binary, "--config-dir", CONFIG_DIR, *args],
            cwd=self.root, capture_output=True, text=True, timeout=60,
        )
        if check:
            assert result.returncode == 0, f"{args}\n{result.stdout}\n{result.stderr}"
        return result

    def file(self, finding_id, severity="HIGH", category="bug/logic",
             location="a.py:10", reachability="user_reachable",
             pattern_id=None):
        """`pattern_id` is omitted rather than passed empty: the engine's
        `^PAT-\\d+$` refuses an empty string, so a blank one is not a
        no-op but a rejected event."""
        attribution = ["--field", f"pattern_id={pattern_id}"] if pattern_id else []
        self.sah("event", "finding", "--field", f"id={finding_id}",
                 "--field", f"severity={severity}", "--field", f"category={category}",
                 "--field", f"location={location}", "--field", "perspective=component",
                 "--field", f"reachability={reachability}",
                 "--field", "description=holtz text", *attribution, *_COMMON)

    def findings(self):
        result = self.sah("query", "--type", "finding", "--format", "jsonl")
        return [json.loads(line) for line in result.stdout.splitlines() if line.strip()]

    def defer(self, finding_id):
        """The row the theoretical courier writes when such a finding is filed."""
        self.sah("event", "finding_deferred", "--field", f"id={finding_id}",
                 "--field", "reason=theoretical", *_COMMON)

    def resolve(self, finding_id):
        self.sah("event", "finding_resolved", "--field", f"id={finding_id}",
                 "--field", "commit_hash=0123abc", *_COMMON)

    def deferrals(self):
        result = self.sah("query", "--type", "finding_deferred", "--format", "jsonl")
        return [json.loads(line) for line in result.stdout.splitlines() if line.strip()]

    def run_merge(self, justine_md, *extra):
        path = os.path.join(self.root, "justine-punchlist.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(justine_md)
        report = os.path.join(self.root, "MERGE-REPORT.md")
        return subprocess.run(
            [sys.executable, os.path.join(SCRIPTS_DIR, "merge_punchlists.py"),
             "--justine", path, "--report", report, "--cwd", self.root, *extra],
            capture_output=True, text=True, timeout=120,
        )

    def report(self):
        with open(os.path.join(self.root, "MERGE-REPORT.md"), encoding="utf-8") as fh:
            return fh.read()


# BJ-001 at `app/auth.py:47`, read as the bug a test files there as BH-001.
_ONE_BUG = ("--same", "BH-001:BJ-001")


@pytest.fixture
def board(tmp_path):
    return _Board(str(tmp_path))


@pytest.mark.integration
class TestEndToEnd:

    def test_a_justine_only_finding_lands_on_the_ledger_under_her_id(self, board):
        board.file("BH-001", location="a.py:10")
        result = board.run_merge(_JUSTINE_VALIDATED)
        assert result.returncode == 0, result.stderr
        ids = {f.get("id") or f.get("fields", {}).get("id") for f in board.findings()}
        assert {"BH-001", "BJ-001", "BJ-002"} <= ids

    def test_a_merged_finding_lands_carrying_her_lens(self, board):
        """V4 (first half) — the lens she stated is on the ledger row.

        The second half of V4 — that the lens's own completion gate then names
        the finding — cannot be driven here: `all_findings_closed` is still
        run-wide, which is item 3, and W07 is the unit that scopes it.
        """
        board.file("BH-001", location="a.py:10")
        result = board.run_merge(_JUSTINE_VALIDATED)
        assert result.returncode == 0, result.stderr
        rows = {
            (f.get("id") or f.get("fields", {}).get("id")):
                (f.get("perspective") or f.get("fields", {}).get("perspective"))
            for f in board.findings()
        }
        assert rows["BJ-001"] == "security"

    def test_the_engine_refuses_a_lens_that_is_not_one(self, board):
        """W06's V8 rider: the engine refuses a lens outside the set.

        `perspective` names `[sets.perspective]` (sahjhan 0.29.0,
        holtz#ho-j0j2a5k), so a non-member is refused at the `event` call and
        nothing is appended. Justine's side is validated markdown; Holtz's
        side is read back from this ledger, and now cannot carry a lens no
        gate asks about either. The member lens through the same command is
        the control: the refusal is the lens's, not the command's.
        """
        def file(finding_id, lens):
            return board.sah(
                "event", "finding", "--field", f"id={finding_id}",
                "--field", "severity=LOW", "--field", "category=bug/logic",
                "--field", "location=z.py:1", "--field", f"perspective={lens}",
                "--field", "reachability=theoretical",
                "--field", "description=text", *_COMMON, check=False,
            )

        assert "not-a-lens" not in vp.read_protocol_set("perspective")
        refused = file("BH-009", "not-a-lens")
        landed = file("BH-010", "concurrency")
        assert refused.returncode == 4, refused.stdout + refused.stderr
        assert "is not a member of set 'perspective'" in refused.stderr
        assert landed.returncode == 0, landed.stderr
        ids = {f.get("id") or f.get("fields", {}).get("id") for f in board.findings()}
        assert "BH-009" not in ids
        assert "BH-010" in ids

    def test_a_lensless_item_that_skipped_the_validator_is_refused_by_name(self, board):
        """`DEFAULT_PERSPECTIVE` reached, and what it does once it is.

        `_JUSTINE`'s BJ-002 states no lens, which `validate_punchlist` refuses
        (V5). Merged without that step, it falls back to `unspecified`, which
        `[events.finding]`'s `perspective` refuses: the merge exits 1 naming
        BJ-002, and still files BJ-001.
        """
        board.file("BH-001", location="a.py:10")
        result = board.run_merge(_JUSTINE)
        assert result.returncode == 1, result.stdout + result.stderr
        assert "BJ-002: error: field 'perspective' value 'unspecified'" in result.stderr
        ids = {f.get("id") or f.get("fields", {}).get("id") for f in board.findings()}
        assert "BJ-001" in ids
        assert "BJ-002" not in ids

    def test_a_matched_justine_finding_is_not_refiled(self, board):
        """Agreement records nothing — `merge-protocol.md:36`."""
        board.file("BH-001", location="app/auth.py:47", category="bug/security")
        assert board.run_merge(_JUSTINE_VALIDATED, *_ONE_BUG).returncode == 0
        ids = [_flat(f)["id"] for f in board.findings()]
        assert "BJ-001" not in ids
        assert "BJ-002" in ids

    def test_a_pair_the_agent_does_not_name_is_filed(self, board):
        """One place, one category, and the agent read two bugs."""
        board.file("BH-001", location="app/auth.py:47", category="bug/security")
        result = board.run_merge(_JUSTINE_VALIDATED, "--same", "none")
        assert result.returncode == 0, result.stderr
        assert sorted(_flat(f)["id"] for f in board.findings()) == ["BH-001", "BJ-001", "BJ-002"]
        assert "1 other pair(s) at the same place" in board.report()

    def test_pairs_nobody_has_read_stop_the_merge(self, board):
        """The refusal names both commands, and nothing is filed or reported."""
        board.file("BH-001", location="app/auth.py:47", category="bug/security")
        result = board.run_merge(_JUSTINE_VALIDATED)
        assert result.returncode == 1
        assert "--pairs" in result.stderr and "--same none" in result.stderr
        assert [_flat(f)["id"] for f in board.findings()] == ["BH-001"]
        assert not os.path.exists(os.path.join(board.root, "MERGE-REPORT.md"))

    def test_a_name_that_is_not_a_pair_files_nothing(self, board):
        board.file("BH-001", location="app/auth.py:47", category="bug/security")
        result = board.run_merge(_JUSTINE_VALIDATED, "--same", "BH-001:BJ-001", "BH-001:BJ-002")
        assert result.returncode == 1
        assert "BH-001:BJ-002: not a pair the pairs file lists" in result.stderr
        assert [_flat(f)["id"] for f in board.findings()] == ["BH-001"]

    def test_listing_the_pairs_writes_that_file_and_nothing_else(self, board):
        board.file("BH-001", location="app/auth.py:47", category="bug/security")
        result = board.run_merge(_JUSTINE_VALIDATED, "--pairs")
        assert result.returncode == 0, result.stderr
        with open(os.path.join(board.root, mp.PAIRS_FILE), encoding="utf-8") as fh:
            text = fh.read()
        assert "holtz text" in text and "No email validation." in text
        assert [_flat(f)["id"] for f in board.findings()] == ["BH-001"]
        assert not os.path.exists(os.path.join(board.root, "MERGE-REPORT.md"))

    def test_a_merge_run_again_files_nothing_twice(self, board):
        """The first run stops at BJ-002, whose lens the engine refuses. The
        second runs on the mended punchlist, over a board that has BJ-001."""
        board.file("BH-001", location="app/auth.py:47", category="bug/security")
        assert board.run_merge(_JUSTINE, "--same", "none").returncode == 1
        result = board.run_merge(_JUSTINE_VALIDATED)
        assert result.returncode == 0, result.stderr
        assert [_flat(f)["id"] for f in board.findings()] == ["BH-001", "BJ-001", "BJ-002"]
        assert "**Holtz findings:** 1\n**Justine findings:** 2\n" in board.report()

    def test_two_of_hers_refile_him_once_at_the_highest(self, board):
        """The board keeps the last filing per id, so a second, lower re-file
        would take back the first."""
        both = _JUSTINE_VALIDATED.replace(
            "**Location:** `README.md:34`", "**Location:** `app/auth.py:48`").replace(
            "**Severity:** LOW\n", "**Severity:** MEDIUM\n")
        board.file("BH-001", location="app/auth.py:47", category="bug/security",
                   severity="LOW")
        result = board.run_merge(both, "--same", "BH-001:BJ-001", "BH-001:BJ-002")
        assert result.returncode == 0, result.stderr
        assert [(_flat(f)["id"], _flat(f)["severity"]) for f in board.findings()] == [
            ("BH-001", "LOW"), ("BH-001", "HIGH")]

    def test_a_higher_justine_severity_refiles_holtz_id(self, board):
        """V1 (item 25) — the escalation changes `severity` and **nothing else**.

        The old version asserted `len(filings) == 2` and the new severity, and
        never read the fields the re-file was destroying. Comparing the two
        filings field by field is what makes this a guard: any field the merge
        drops on the way through shows up here as a difference it did not
        earn. `seq` and the merge's own provenance are excluded because they
        are *supposed* to differ — a second filing is a second event, recorded
        by the merge in the merge phase.
        """
        board.file("BH-001", location="app/auth.py:47", category="bug/security",
                   severity="LOW", reachability="user_reachable",
                   pattern_id="PAT-007")
        assert board.run_merge(_JUSTINE_VALIDATED, *_ONE_BUG).returncode == 0
        filings = [f for f in board.findings()
                   if (f.get("id") or f.get("fields", {}).get("id")) == "BH-001"]
        assert len(filings) == 2, "the higher severity was not re-filed"

        before, after = (_declared(f) for f in filings)
        assert after["severity"] == "HIGH"
        assert before["severity"] == "LOW", "the fixture did not set up an escalation"

        # `phase`/`step`/`auditor` are the merge's own provenance and are
        # *supposed* to move: a second filing is a second event, recorded by
        # the merge in the merge phase. Everything else the finding carries is
        # the finding's, and the escalation decides one field of it.
        provenance = {"severity", "phase", "step", "auditor"}
        changed = {
            key for key in set(before) | set(after)
            if key not in provenance and before.get(key) != after.get(key)
        }
        assert not changed, (
            "the re-file altered fields the escalation does not decide: "
            + ", ".join(
                f"{key} {before.get(key)!r} -> {after.get(key)!r}"
                for key in sorted(changed)
            )
        )

    def test_the_escalation_keeps_the_grading_that_routes_it(self, board):
        """V2 + V3 (item 25). The re-file must not re-grade reachability.

        `_HOLTZ_SQL` did not select `reachability`, so every Holtz `Finding`
        was built at `DEFAULT_REACHABILITY = "theoretical"` and the escalation
        wrote that back. The path that exists to say *this is worse than you
        thought* was the one path that took the finding off the board:
        `theoretical` auto-defers, `all_critical_resolved` then reads true —
        a fourth route to closing a CRITICAL with no fix — and `fix_commit`
        refuses it afterwards because `item_is_user_reachable` does.
        """
        board.file("BH-001", location="app/auth.py:47", category="bug/security",
                   severity="LOW", reachability="user_reachable")
        assert board.run_merge(_JUSTINE_VALIDATED, *_ONE_BUG).returncode == 0

        after = _flat([f for f in board.findings()
                       if _flat(f).get("id") == "BH-001"][-1])
        assert after["reachability"] == "user_reachable", (
            "the escalation re-graded the finding to "
            f"{after['reachability']!r} — the merge destroyed the grading it "
            "routes on"
        )

    def test_the_escalated_finding_is_not_swept_as_theoretical(self, board):
        """V3's other half, read through the predicate that does the sweeping.

        Asserting the field is one thing; asserting the *population* is what
        says the consequence is gone. `open_theoretical_findings` is the
        courier's own query, read from `protocol.toml` rather than restated.
        """
        board.file("BH-001", location="app/auth.py:47", category="bug/security",
                   severity="LOW", reachability="user_reachable")
        assert board.run_merge(_JUSTINE_VALIDATED, *_ONE_BUG).returncode == 0

        rows = json.loads(board.sah(
            "query", _named_query("open_theoretical_findings"),
            "--format", "json").stdout)
        assert "BH-001" not in [r.get("id") for r in rows], (
            "the escalated finding is in the auto-deferral population"
        )
        assert not [f for f in board.deferrals() if _flat(f).get("id") == "BH-001"]

    def test_the_escalation_keeps_the_round_it_belongs_to(self, board):
        """V4 (item 25). `pattern_id` survives the re-file.

        D25 grades by latest filing, so a re-file without `pattern_id` takes
        the sibling out of its round's population — and the round cap and the
        close-as-many-as-you-open obligation both stop seeing it. An escalation
        would silently discharge backpressure.
        """
        board.file("BH-001", location="app/auth.py:47", category="bug/security",
                   severity="LOW", pattern_id="PAT-007")
        assert board.run_merge(_JUSTINE_VALIDATED, *_ONE_BUG).returncode == 0

        after = _flat([f for f in board.findings()
                       if _flat(f).get("id") == "BH-001"][-1])
        assert after.get("pattern_id") == "PAT-007"

    def test_a_lower_justine_severity_changes_nothing(self, board):
        board.file("BH-001", location="app/auth.py:47", category="bug/security",
                   severity="CRITICAL")
        assert board.run_merge(_JUSTINE_VALIDATED, *_ONE_BUG).returncode == 0
        filings = [f for f in board.findings()
                   if (f.get("id") or f.get("fields", {}).get("id")) == "BH-001"]
        assert len(filings) == 1

    def test_a_more_reachable_grade_refiles_holtz_id(self, board):
        """Hers says a user can reach it, so his leaves the hardening batch."""
        board.file("BH-001", location="app/auth.py:47", category="bug/security",
                   reachability="fault_injected", pattern_id="PAT-007")
        result = board.run_merge(_JUSTINE_VALIDATED, *_ONE_BUG)
        assert result.returncode == 0, result.stderr
        before, after = (_declared(f) for f in board.findings() if _flat(f)["id"] == "BH-001")
        changed = {key for key in set(before) | set(after) if before.get(key) != after.get(key)}
        assert changed == {"reachability", "phase", "step"}
        assert after["reachability"] == "user_reachable"
        assert "BJ-001" not in {_flat(f)["id"] for f in board.findings()}
        assert ("- **BH-001:** Holtz=fault_injected, Justine=user_reachable. "
                "Using user_reachable.") in board.report()

    def test_each_grade_is_raised_on_its_own(self, board):
        """The worse severity comes from one of hers, the wider reach from the
        other, and one filing carries both."""
        both = _stated(_stated(_JUSTINE_VALIDATED,
                               "**Location:** `README.md:34`", "**Location:** `app/auth.py:48`"),
                       "**Reachability:** user_reachable", "**Reachability:** fault_injected")
        both = _stated(both, "**Reachability:** theoretical", "**Reachability:** user_reachable")
        board.file("BH-001", location="app/auth.py:47", category="bug/security",
                   severity="MEDIUM", reachability="fault_injected")
        result = board.run_merge(both, "--same", "BH-001:BJ-001", "BH-001:BJ-002")
        assert result.returncode == 0, result.stderr
        assert [(_flat(f)["id"], _flat(f)["severity"], _flat(f)["reachability"])
                for f in board.findings()] == [
            ("BH-001", "MEDIUM", "fault_injected"), ("BH-001", "HIGH", "user_reachable")]

    def test_an_open_theoretical_finding_she_found_more_reachable_is_raised(self, board):
        """Not deferred yet, so the raise takes it out of the courier's reach."""
        board.file("BH-001", location="app/auth.py:47", category="bug/security",
                   reachability="theoretical")
        assert board.run_merge(_JUSTINE_VALIDATED, *_ONE_BUG).returncode == 0
        rows = json.loads(board.sah(
            "query", _named_query("open_theoretical_findings"), "--format", "json").stdout)
        assert [r["id"] for r in rows] == ["BJ-002"]

    @pytest.mark.parametrize("close", [_Board.defer, _Board.resolve],
                             ids=lambda close: close.__name__)
    def test_a_more_reachable_twin_of_a_closed_finding_is_filed(self, board, close):
        """A closed id stays off the worklist whatever its last filing says."""
        board.file("BH-001", location="app/auth.py:47", category="bug/security",
                   severity="LOW", reachability="theoretical")
        close(board, "BH-001")
        result = board.run_merge(_JUSTINE_VALIDATED, *_ONE_BUG)
        assert result.returncode == 0, result.stderr
        assert sorted((_flat(f)["id"], _flat(f)["reachability"]) for f in board.findings()) == [
            ("BH-001", "theoretical"), ("BJ-001", "user_reachable"), ("BJ-002", "theoretical")]
        report = board.report()
        assert ("- **BH-001:** Holtz=theoretical, Justine=user_reachable. BH-001 is "
                "closed, so BJ-001 is filed as its own finding.") in report
        assert "## Agreement\n0 item(s)" in report
        assert "1 other pair(s) at the same place" in report
        assert "**Merged total:** 3\n" in report

    def test_a_twin_of_a_closed_finding_graded_the_same_is_not_filed(self, board):
        board.file("BH-001", location="README.md:34", reachability="theoretical")
        board.defer("BH-001")
        result = board.run_merge(_JUSTINE_VALIDATED, "--same", "BH-001:BJ-002")
        assert result.returncode == 0, result.stderr
        assert [_flat(f)["id"] for f in board.findings()] == ["BH-001", "BJ-001"]

    def test_a_less_reachable_grade_refiles_nothing(self, board):
        board.file("BH-001", location="README.md:34", reachability="user_reachable")
        result = board.run_merge(_JUSTINE_VALIDATED, "--same", "BH-001:BJ-002")
        assert result.returncode == 0, result.stderr
        assert [_flat(f)["id"] for f in board.findings()] == ["BH-001", "BJ-001"]

    def test_a_name_filed_apart_is_taken_again_on_a_second_run(self, board):
        """The first run files BJ-001 and stops at BJ-002. The agent mends the
        punchlist and repeats its command, names included."""
        board.file("BH-001", location="app/auth.py:47", category="bug/security",
                   reachability="theoretical")
        board.defer("BH-001")
        assert board.run_merge(_JUSTINE, *_ONE_BUG).returncode == 1
        result = board.run_merge(_JUSTINE_VALIDATED, *_ONE_BUG)
        assert result.returncode == 0, result.stderr
        assert "BH-001:BJ-001 stays two findings" in result.stderr
        assert [_flat(f)["id"] for f in board.findings()] == ["BH-001", "BJ-001", "BJ-002"]

    def test_none_beside_a_name_is_refused(self, board):
        """It says both that no pair is one bug and that one is."""
        board.file("BH-001", location="app/auth.py:47", category="bug/security")
        result = board.run_merge(_JUSTINE_VALIDATED, *_ONE_BUG, "none")
        assert result.returncode == 1
        assert "none: not a pair the pairs file lists" in result.stderr
        assert [_flat(f)["id"] for f in board.findings()] == ["BH-001"]

    def test_dry_run_writes_nothing_to_the_ledger(self, board):
        board.file("BH-001", location="a.py:10")
        before = len(board.findings())
        assert board.run_merge(_JUSTINE_VALIDATED, "--dry-run").returncode == 0
        assert len(board.findings()) == before

    def test_the_report_it_writes_satisfies_the_gate(self, board):
        board.file("BH-001", location="a.py:10")
        assert board.run_merge(_JUSTINE_VALIDATED).returncode == 0
        assert validate_merge_report.validate(
            os.path.join(board.root, "MERGE-REPORT.md")) == []

    def test_the_run_context_comes_off_the_ledger(self, board):
        """A courier takes nothing from the working tree it can read from the
        ledger: `project` and `run` are Holtz's own, not arguments."""
        board.file("BH-001", location="a.py:10")
        assert board.run_merge(_JUSTINE_VALIDATED).returncode == 0
        filed = next(f for f in board.findings()
                     if (f.get("id") or f.get("fields", {}).get("id")) == "BJ-001")
        assert (filed.get("project") or filed["fields"]["project"]) == "t"
        assert (filed.get("run") or filed["fields"]["run"]) == "1"


# ── The taught sequence ──────────────────────────────────────────────────────


_TEACH_THE_MERGE = (
    ("agents", "merge-agent.md"),
    ("skills", "holtz", "references", "merge-protocol.md"),
)


class TestTheDocsTeachTheScript:
    """A script nothing invokes never runs — H4's question, asked here too."""

    def _read(self, *parts):
        with open(os.path.join(REPO_ROOT, *parts), encoding="utf-8") as fh:
            return fh.read()

    def test_the_merge_agent_runs_the_script(self):
        assert "merge_punchlists.py" in self._read("agents", "merge-agent.md")

    def test_the_protocol_names_the_script(self):
        assert "merge_punchlists.py" in self._read(
            "skills", "holtz", "references", "merge-protocol.md")

    def test_the_stamp_names_the_step_that_teaches_the_merge(self):
        """`phase` and `step` are constants, so they can drift off the document
        silently. The event says step 9; the file that teaches it must too."""
        phase_merge = self._read("skills", "holtz", "references", "phase-merge.md")
        assert f"Step {mp.MERGE_STEP}" in phase_merge
        assert mp.MERGE_PHASE == "merge"

    @pytest.mark.parametrize("doc", _TEACH_THE_MERGE, ids=lambda d: d[-1])
    def test_the_pairs_are_listed_read_and_named_in_that_order(self, doc):
        """Named first, they are guesses; unread, they are the script's again."""
        text = self._read(*doc)
        listed = text.index("PUNCHLIST.md --pairs")
        read = text.index("Read all of `", listed)
        named = text.index("PUNCHLIST.md --same BH-", read)
        assert "--same none" in text[read:named]
        assert f"docs/holtz/justine/{mp.PAIRS_FILE}`" in text[listed:named]

    @pytest.mark.parametrize("doc", _TEACH_THE_MERGE, ids=lambda d: d[-1])
    def test_every_taught_command_is_one_the_script_takes(self, doc):
        taught = re.findall(r"merge_punchlists\.py\" \\\n\s+(--justine .+)", self._read(*doc))
        assert len(taught) == 2
        listing, merging = (
            mp.build_parser().parse_args(shlex.split(args.replace("{NNN}", "001")))
            for args in taught)
        assert listing.pairs and listing.same is None
        assert not merging.pairs and len(merging.same) == 2
        assert all(re.fullmatch(r"BH-\d+:BJ-\d+", name) for name in merging.same)

    @pytest.mark.parametrize("his,hers", [
        ("BH-011", "BJ-004"), ("BH-022", "BJ-008"), ("BH-031", "BJ-022"),
        ("BH-040", "BJ-031"), ("BH-040", "BJ-032"), ("BH-052", "BJ-040"),
    ])
    def test_a_worked_example_is_a_pair_the_script_lists(self, his, hers):
        text = self._read("skills", "holtz", "references", "merge-examples.md")

        def location(finding_id):
            block = text[text.index(f"### {finding_id}:"):]
            return re.search(r"^\*\*Location:\*\* (.+)$", block, re.M).group(1)

        assert mp.same_place(holtz(his, location=location(his)),
                             justine(hers, location=location(hers)))

    def test_the_sections_holtz_checks_are_ones_the_report_has(self):
        step = self._read("skills", "holtz", "references", "phase-merge.md")
        after = step[step.index("**After the merge completes:**"):].split("\n5. ")[0]
        sections = re.findall(r"`(## [^`]+)`", after)
        assert len(sections) == 3
        report = mp.render_report(mp.Merge(), date="2026-12-25")
        for section in sections:
            assert f"\n{section}\n" in report

    def test_no_contradiction_is_taught_as_deferred(self):
        """The rule is to leave it open, in the template as well."""
        protocol = self._read("skills", "holtz", "references", "merge-protocol.md")
        template = protocol[protocol.index("\n## Contradictions\n"):].split("\n## ")[1]
        assert "Justine says" in template
        assert "defer" not in template.lower()

    def test_the_agent_decides_only_what_the_script_cannot(self):
        """If the doc still teaches hand classification, the script saved
        nothing."""
        agent = self._read("agents", "merge-agent.md")
        assert "contradiction" in agent.lower()
        for gone in ("Sort both by file path", "Classify each item pair"):
            assert gone not in agent, (
                f"{gone!r} is still taught by hand — the script does it now")
