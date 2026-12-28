#!/usr/bin/env python3
"""Merge Justine's punchlist into Holtz's ledger (P4.1).

``merge-protocol.md`` calls the merge mechanical and deterministic, and it is —
every rule in it is a comparison of two records. It ran 36.7 minutes as a
subagent hand-writing throwaway ``python3 -c`` scripts over 354 findings. This
is that protocol, executed.

Two judgments about two prose arguments stay with the agent:

- **Whether two findings at one place are one bug.** Two bugs can share a line, a
  range and a category, and a pair joined wrongly drops Justine's copy. So
  ``--pairs`` writes every same-place pair to a file, and ``--same`` takes the
  ones the agent read as one bug. A pair nobody names stays two findings.
- **A contradiction**, where one auditor verified as correct what the other filed
  as a bug. The script surfaces *candidates* — a verification phrase over a file
  both auditors named — and records each finding under its ordinary class
  regardless. Nothing here defers, drops or resolves a candidate.

Reads the ledger through ``sahjhan query`` (daemon-free, so it runs in the
agent's sandboxed shell) and writes through ``sahjhan event finding``, which is
a normal event and therefore a direct ledger append — no courier needed, unlike
the restricted events ``stale_sweep.py`` and ``pattern_round.py`` produce.

Usage::

    python3 merge_punchlists.py --justine docs/holtz/justine/PUNCHLIST.md --pairs
    python3 merge_punchlists.py --justine <path> --same BH-006:BJ-063 BH-004:BJ-001
    python3 merge_punchlists.py --justine <path> --same none --dry-run
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, field, replace
from datetime import date
from typing import NamedTuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_SKILL_SCRIPTS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "skills", "holtz", "scripts",
)
sys.path.insert(0, _SKILL_SCRIPTS)

from _ledger_query import query_ledger, sahjhan_target  # noqa: E402

from impact_graph import ENTITY_PATTERNS  # noqa: E402
from validate_punchlist import parse_punchlist  # noqa: E402

# Where the merge happens: `phase-merge.md`, Step 9. Constants rather than
# arguments for the same reason `stale_sweep.py` carries SWEEP_STEP — a value
# the agent supplies is a value the agent can get wrong. Pinned against the
# document by `test_the_stamp_names_the_step_that_teaches_the_merge`.
MERGE_PHASE = "merge"
MERGE_STEP = "9"

SEVERITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
REACHABILITY_ORDER = ["user_reachable", "fault_injected", "theoretical"]

# `merge-protocol.md`, "Same Place": "within 5 of each other (inclusive)".
LINE_PROXIMITY = 5

# Beside her punchlist, so archiving her directory archives what was read.
PAIRS_FILE = "SAME-PLACE.md"

# What ``--same`` takes when no pair is one bug.
NO_PAIR = "none"

# A finding that never stated its reachability has not established one, which
# is `theoretical`'s own definition — the same answer `migrate_legacy.py` gives
# an archived finding filed before the field existed.
DEFAULT_REACHABILITY = "theoretical"

# A fail-safe, not a value the board should carry: it is not a member of
# `[sets.perspective]`, and `[events.finding]`'s `perspective` names that set,
# so the engine refuses a filing that carries it and the merge exits 1 naming
# the finding. `validate_punchlist.py` rejects a punchlist item that does not
# state a declared `**Lens:**`, so nothing reaching the merge from Justine's
# side can be defaulted here. Kept rather than deleted: the Holtz side is read
# from the ledger, and a row that somehow lacks the field should fail its
# re-file by name rather than raise a KeyError mid-merge.
DEFAULT_PERSPECTIVE = "unspecified"

# `merge-protocol.md:81`: an explicit statement that the other auditor's
# finding is not a bug. Deliberately over-broad — these are candidates for a
# human-equivalent reading, and a missed contradiction is the expensive one.
_CONTRADICTION_PHRASES = (
    "not a bug",
    "not actually a bug",
    "correct behavior",
    "correct behaviour",
    "working as intended",
    "by design",
    "intentional",
    "false positive",
    "verified correct",
    "is correct",
)

_LOCATION_LINE = re.compile(r":(\d+)(?:-\d+)?\s*$")
_LOCATION_SYMBOL = re.compile(
    r"\(\s*(?:function|method|class)\s+`?([A-Za-z_][\w.]*)`?\s*\)", re.I
)

# One line or range. The lookahead keeps `10, 2048.py:3` from reading 2048 as a
# line of the file before it.
_SPAN = r"\d+(?:\s*[-–]\s*\d+)?(?![\w/]|\.\w)"
_SPANS = rf"{_SPAN}(?:\s*(?:[,;]|,?\s*\band\b)\s*{_SPAN})*"
_PATH_AT_LINES = re.compile(rf"(?P<path>[^\s,;:()]+):(?P<lines>{_SPANS})")
# A path with no line is known by its extension, so prose around it is not one.
_PATH_ALONE = r"(?<![\w./])(?P<alone>[\w.@+*{}/-]*\.[A-Za-z]\w*)"
_PLACE = re.compile(rf"{_PATH_AT_LINES.pattern}|{_PATH_ALONE}")
_INNERMOST_PARENS = re.compile(r"\([^()]*\)")


class Location(NamedTuple):
    """What a `location` string locates: a file, maybe a line, maybe a symbol."""

    path: str
    line: int | None
    symbol: str | None


class Place(NamedTuple):
    """One of the places a `location` names. ``start`` and ``end`` are both
    lines or both None."""

    path: str
    start: int | None
    end: int | None
    symbol: str | None


@dataclass
class Finding:
    """One auditor's record of one defect, from either side of the merge."""

    id: str
    severity: str
    category: str
    location: str
    description: str
    reachability: str = DEFAULT_REACHABILITY
    perspective: str = DEFAULT_PERSPECTIVE
    # Carried, not re-derived. Only the filing knows it, and the merge re-files
    # on escalation: dropping it here would make the one path that says "this is
    # worse than you thought" the path that takes the finding out of its round.
    #
    # It defaults empty and is *omitted* at the write rather than sent blank —
    # the engine's `^PAT-\d+$` refuses an empty string, so a blank one is a
    # rejected event, not an absent field.
    pattern_id: str = ""
    # Resolved or deferred: off the worklist, whatever a later filing says.
    closed: bool = False


@dataclass
class Merge:
    """The protocol's five classes.

    ``severity_disagreements`` is a **subset** of ``agreements``, not a sixth
    class: `merge-protocol.md:56` counts it inside the Agreement total and says
    explicitly that it is not double-counted. Keeping one list and a view of it
    is what makes the two numbers unable to disagree.
    ``reachability_disagreements`` is a second view of the same list.

    ``filed_apart`` holds the pairs that are one bug and stay two findings: she
    graded it more reachable, and his is closed, so raising his would leave the
    bug off the board. They are not in ``agreements``.
    """

    agreements: list[tuple[Finding, Finding]] = field(default_factory=list)
    severity_disagreements: list[tuple[Finding, Finding]] = field(default_factory=list)
    reachability_disagreements: list[tuple[Finding, Finding]] = field(default_factory=list)
    filed_apart: list[tuple[Finding, Finding]] = field(default_factory=list)
    holtz_only: list[Finding] = field(default_factory=list)
    justine_only: list[Finding] = field(default_factory=list)
    contradiction_candidates: list[tuple[Finding, str]] = field(default_factory=list)


# ── Locations ────────────────────────────────────────────────────────────────


def parse_places(raw: str) -> list[Place]:
    """Every place a `location` names, in the order it names them.

    `location` is free text. The spellings runs write are in
    ``TestPlaces``: lists (``a.py:10, 20-25``), several files
    (``a.py:1;b.py:2``, ``a.py:39 and a.py:51``), and a comment after each
    (``a.py:10 (why), 20 (why)``). A line named only inside a comment belongs to
    no file; a ``path:line`` inside one is a place of its own.
    """
    text = (raw or "").replace("`", "")
    symbols = {match.start(): match.group(1) for match in _LOCATION_SYMBOL.finditer(text)}

    # Blank each comment in place, so an offset still points into `text`.
    outside, comments = text, []
    while match := _INNERMOST_PARENS.search(outside):
        comments.append(match.group(0))
        outside = outside[:match.start()] + " " * len(match.group(0)) + outside[match.end():]

    places = []
    for match in _PLACE.finditer(outside):
        next_word = len(text) - len(text[match.end():].lstrip())
        places += _places_of(match, symbols.get(next_word))
    for comment in comments:
        for match in _PATH_AT_LINES.finditer(comment):
            places += _places_of(match, None)
    if places:
        return places

    only = _whole_location(raw)
    return [Place(only.path, only.line, only.line, only.symbol)] if only.path else []


def _places_of(match: re.Match[str], symbol: str | None) -> list[Place]:
    """One `Place` per line or range the match lists, or one with no line."""
    found = match.groupdict()
    if not found.get("path"):
        return [Place(found["alone"], None, None, symbol)]
    places = []
    for span in re.findall(_SPAN, found["lines"]):
        lines = [int(n) for n in re.findall(r"\d+", span)]
        places.append(Place(found["path"], min(lines), max(lines), symbol))
    return places


def parse_location(raw: str) -> Location:
    """The first place a `location` names, as path, line and symbol."""
    places = parse_places(raw)
    if not places:
        return _whole_location(raw)
    first = places[0]
    return Location(first.path, first.start, first.symbol)


def _whole_location(raw: str) -> Location:
    """A `location` read as one place, for a file with no extension or prose."""
    text = (raw or "").strip()
    symbol = None
    match = _LOCATION_SYMBOL.search(text)
    if match:
        symbol = match.group(1)
        text = text[: match.start()] + text[match.end():]
    text = text.strip().strip("`").strip()

    line = None
    line_match = _LOCATION_LINE.search(text)
    if line_match:
        line = int(line_match.group(1))
        text = text[: line_match.start()]
    return Location(text.strip().strip("`").strip(), line, symbol)


def _symbol_body(cwd: str, path: str, symbol: str) -> tuple[int, int] | None:
    """The 1-indexed line span of ``symbol``'s body, or None if unresolvable.

    Definition line by the same patterns `impact_graph.py` locates entities
    with; extent by indentation, which is exact for Python and an
    approximation elsewhere. Unresolvable is a real answer: the file may not
    exist in this checkout, and an unresolved span must not manufacture a
    match — the pair simply falls through to the other proximity options.
    """
    try:
        with open(os.path.join(cwd, path), encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
    except OSError:
        return None

    patterns = [
        re.compile(p.format(name=re.escape(symbol)))
        for p in ENTITY_PATTERNS["function"] + ENTITY_PATTERNS["class"]
    ]
    start = None
    for index, text in enumerate(lines):
        if any(p.search(text) for p in patterns):
            start = index
            break
    if start is None:
        return None

    indent = len(lines[start]) - len(lines[start].lstrip())
    end = len(lines)
    for index in range(start + 1, len(lines)):
        text = lines[index]
        if text.strip() and (len(text) - len(text.lstrip())) <= indent:
            end = index
            break
    return start + 1, end


def _near(left: Place, right: Place, cwd: str) -> bool:
    """`merge-protocol.md`, "Same Place" — one place of each finding."""
    if left.path != right.path:
        return False
    if left.symbol and left.symbol == right.symbol:
        return True
    if left.start is not None and right.start is not None:
        assert left.end is not None and right.end is not None
        return (left.start - right.end <= LINE_PROXIMITY
                and right.start - left.end <= LINE_PROXIMITY)

    # One side names lines, the other a symbol: they must meet inside its body.
    for lines, named in ((left, right), (right, left)):
        if lines.start is not None and lines.end is not None and named.symbol:
            body = _symbol_body(cwd, left.path, named.symbol)
            return body is not None and lines.start <= body[1] and lines.end >= body[0]

    return not (left.start or right.start or left.symbol or right.symbol)


def same_place(holtz: Finding, justine: Finding, cwd: str = ".") -> bool:
    """Whether any place one names is near any place the other names.

    It says the two are worth reading together, not that they are one bug: two
    bugs can share a line, a range and a category.
    """
    return any(
        _near(left, right, cwd)
        for left in parse_places(holtz.location)
        for right in parse_places(justine.location)
    )


def same_place_pairs(
    holtz: list[Finding], justine: list[Finding], cwd: str = "."
) -> list[tuple[Finding, Finding]]:
    """Every pair at one place, for the merge agent to read. Any category."""
    return [
        (h, j)
        for h in sorted(holtz, key=_sort_key)
        for j in sorted(justine, key=_sort_key)
        if same_place(h, j, cwd)
    ]


def named_pairs(
    names: list[str], pairs: list[tuple[Finding, Finding]]
) -> tuple[list[tuple[Finding, Finding]], list[str]]:
    """The pairs ``--same`` names, and what is wrong with the names.

    A named pair drops Justine's copy, so a name has to be one the pairs file
    lists: a mistyped id would drop a finding nobody read. One of hers can
    repeat one of Holtz's, not two; one of his can be repeated by several.
    """
    listed = {(h.id, j.id): (h, j) for h, j in pairs}
    same: list[tuple[Finding, Finding]] = []
    problems: list[str] = []
    taken: dict[str, str] = {}
    for name in dict.fromkeys(names):
        holtz_id, _, justine_id = name.partition(":")
        pair = listed.get((holtz_id, justine_id))
        if pair is None:
            problems.append(f"{name}: not a pair the pairs file lists")
        elif justine_id in taken:
            problems.append(f"{name}: {justine_id} is already named with {taken[justine_id]}")
        else:
            taken[justine_id] = holtz_id
            same.append(pair)
    return same, problems


# ── Classification ───────────────────────────────────────────────────────────


def _severity_rank(severity: str) -> int:
    try:
        return SEVERITY_ORDER.index(severity.upper())
    except ValueError:
        return len(SEVERITY_ORDER)


def _reachability_rank(reachability: str) -> int:
    try:
        return REACHABILITY_ORDER.index(reachability)
    except ValueError:
        return len(REACHABILITY_ORDER)


def _raised(finding: Finding, twin: Finding) -> Finding:
    """``finding`` at the higher severity and the wider reach of the two.

    Each grade on its own, and nothing else: every other value is the finding's
    and is carried through. ``min`` keeps the finding's own on a tie.
    """
    return replace(
        finding,
        severity=min(finding.severity, twin.severity.upper(), key=_severity_rank),
        reachability=min(finding.reachability, twin.reachability, key=_reachability_rank),
    )


def _sort_key(finding: Finding) -> tuple[str, str, int, str]:
    """File, then category, then location: the order the lists are printed in.

    Items carrying a line number sort before items carrying only a symbol,
    which is what the ``0``/``1`` discriminator does.
    """
    location = parse_location(finding.location)
    if location.line is not None:
        return location.path, finding.category, 0, f"{location.line:012d}"
    return location.path, finding.category, 1, location.symbol or ""


def _contradiction_quote(text: str) -> str | None:
    """The sentence carrying a verification phrase, if there is one."""
    for sentence in re.split(r"(?<=[.!?])\s+", " ".join((text or "").split())):
        lowered = sentence.lower()
        if any(phrase in lowered for phrase in _CONTRADICTION_PHRASES):
            return sentence.strip()
    return None


def _files(finding: Finding) -> set[str]:
    return {place.path for place in parse_places(finding.location)}


def classify(
    holtz: list[Finding], justine: list[Finding],
    same: list[tuple[Finding, Finding]],
) -> Merge:
    """Bucket by the protocol's five classes, given the pairs that are one bug.

    ``same`` is the merge agent's reading, through `named_pairs`. A pair it does
    not name is two findings, and both stay on the board.
    """
    result = Merge()
    for h, j in same:
        more_reachable = _reachability_rank(j.reachability) < _reachability_rank(h.reachability)
        apart = h.closed and more_reachable
        (result.filed_apart if apart else result.agreements).append((h, j))
    result.severity_disagreements = [
        (h, j) for h, j in result.agreements if h.severity.upper() != j.severity.upper()
    ]
    result.reachability_disagreements = [
        (h, j) for h, j in result.agreements if h.reachability != j.reachability
    ]
    repeated = {h.id for h, _ in result.agreements}
    repeats = {j.id for _, j in result.agreements}
    result.holtz_only = [f for f in sorted(holtz, key=_sort_key) if f.id not in repeated]
    result.justine_only = [f for f in sorted(justine, key=_sort_key) if f.id not in repeats]

    # A contradiction is a disagreement, so a verification phrase only counts
    # against a file the other auditor also named.
    holtz_files = set().union(*map(_files, holtz))
    justine_files = set().union(*map(_files, justine))
    for finding, other_files in (
        [(f, holtz_files) for f in justine] + [(f, justine_files) for f in holtz]
    ):
        quote = _contradiction_quote(finding.description)
        if quote and _files(finding) & other_files:
            result.contradiction_candidates.append((finding, quote))

    return result


# ── Reading each side ────────────────────────────────────────────────────────


def justine_findings(path: str) -> list[Finding]:
    """Her punchlist, parsed. It is the only copy — she keeps no ledger."""
    with open(path, encoding="utf-8") as fh:
        content = fh.read()

    findings = []
    for item in parse_punchlist(content):
        description = "\n\n".join(
            part for part in (
                item.problem,
                f"Evidence: {item.evidence}" if item.evidence else "",
                f"Discovery Chain: {item.discovery_chain}" if item.discovery_chain else "",
            ) if part
        ) or item.title
        findings.append(Finding(
            id=item.id,
            severity=item.severity or "LOW",
            category=item.category,
            location=item.location,
            description=description,
            reachability=item.reachability or DEFAULT_REACHABILITY,
            perspective=item.perspective or DEFAULT_PERSPECTIVE,
        ))
    return findings


# Every field the merge can re-file, not just the ones it compares. A column
# missing here does not read as absent downstream — it reads as the dataclass
# default, and `apply_merge` then writes that default back over a graded row.
# `reachability` is the one that cost: absent from this list, every Holtz
# finding was built `theoretical`, and escalation re-filed it that way.
_HOLTZ_SQL = """
SELECT id, severity, category, location, perspective, description,
       reachability, pattern_id, seq
FROM events WHERE type='finding' ORDER BY seq
"""

_CLOSED_SQL = """
SELECT DISTINCT id FROM events WHERE type IN ('finding_resolved', 'finding_deferred')
"""

_CONTEXT_SQL = """
SELECT project, run FROM events
WHERE project IS NOT NULL AND run IS NOT NULL ORDER BY seq DESC LIMIT 1
"""


def _optional(value: object) -> str:
    """An optional ledger column as a string, with SQL's absent spelled "".

    `sahjhan query --format json` renders an absent optional column as the
    **string** ``"NULL"``, not as ``null`` and not as ``""`` — so
    ``str(row.get(...) or "")`` keeps it, and the merge would then re-file
    ``pattern_id=NULL``, which the engine's ``^PAT-\\d+$`` refuses outright.
    The whole escalation fails on a finding that simply had no pattern.
    """
    text = "" if value is None else str(value)
    return "" if text.upper() == "NULL" else text


def holtz_findings(binary: str, config_dir: str, cwd: str) -> tuple[list[Finding], str]:
    """Holtz's board, last filing per id — the rule the punchlist renders by."""
    rows, problem = query_ledger(binary, config_dir, cwd, _HOLTZ_SQL)
    if rows is None:
        return [], problem
    closed_rows, problem = query_ledger(binary, config_dir, cwd, _CLOSED_SQL)
    if closed_rows is None:
        return [], problem
    closed = {str(row.get("id") or "") for row in closed_rows}
    by_id: dict[str, Finding] = {}
    for row in rows:
        finding_id = str(row.get("id") or "")
        if not finding_id:
            continue
        by_id[finding_id] = Finding(
            id=finding_id,
            severity=str(row.get("severity") or "LOW"),
            category=str(row.get("category") or ""),
            location=str(row.get("location") or ""),
            description=str(row.get("description") or ""),
            perspective=str(row.get("perspective") or DEFAULT_PERSPECTIVE),
            # `DEFAULT_REACHABILITY` is Justine's fail-safe, not this side's:
            # `reachability` is a required, pattern-enforced field on
            # `[events.finding]`, so a row on this board always states one and
            # the fallback is unreachable here. Defaulting a *stated* grading
            # is what item 25 was.
            reachability=str(row.get("reachability") or DEFAULT_REACHABILITY),
            pattern_id=_optional(row.get("pattern_id")),
            closed=finding_id in closed,
        )
    return list(by_id.values()), ""


def run_context(binary: str, config_dir: str, cwd: str) -> tuple[tuple[str, str] | None, str]:
    """``(project, run)`` as Holtz has been recording them.

    Read from the ledger rather than taken as arguments: every value a merge
    needs is already on the record Holtz wrote, and a second spelling of it is
    a second thing that can be wrong.
    """
    rows, problem = query_ledger(binary, config_dir, cwd, _CONTEXT_SQL)
    if rows is None:
        return None, problem
    if not rows:
        return None, "no event in this ledger names a project and run"
    return (str(rows[0].get("project") or ""), str(rows[0].get("run") or "")), ""


# ── Writing ──────────────────────────────────────────────────────────────────


def _record(
    binary: str, config_dir: str, cwd: str, finding: Finding,
    auditor: str, project: str, run: str,
) -> str:
    """Append one `finding` event. Returns "" or a problem."""
    result = subprocess.run(
        [binary, "--config-dir", config_dir, "event", "finding",
         "--field", f"project={project}", "--field", f"run={run}",
         "--field", f"auditor={auditor}",
         "--field", f"phase={MERGE_PHASE}", "--field", f"step={MERGE_STEP}",
         "--field", f"id={finding.id}", "--field", f"severity={finding.severity}",
         "--field", f"category={finding.category}",
         "--field", f"location={finding.location}",
         "--field", f"perspective={finding.perspective}",
         "--field", f"reachability={finding.reachability}",
         "--field", f"description={finding.description}",
         # Omitted when the finding has none: `pattern_id` is `optional` in
         # `[events.finding]` but pattern-constrained, so a blank one is a
         # refused event rather than an unset field.
         *(["--field", f"pattern_id={finding.pattern_id}"]
           if finding.pattern_id else [])],
        cwd=cwd, capture_output=True, text=True, timeout=60,
    )
    if result.returncode != 0:
        return f"{finding.id}: {result.stderr.strip() or result.stdout.strip()}"
    return ""


def apply_merge(
    binary: str, config_dir: str, cwd: str, merge: Merge, project: str, run: str,
    recorded: set[str] | frozenset[str] = frozenset(),
) -> list[str]:
    """Record what the merge owes the ledger. Returns the problems.

    Two writes, both from `merge-protocol.md`'s table: every unmatched Justine
    finding under her own id, and Holtz's id re-filed where her severity is
    higher or her reachability wider. Any other Agreement records nothing.
    Several of hers can repeat one of his, so he is re-filed once, raised by all
    of them: the board keeps the last filing per id. ``recorded`` holds her ids
    an earlier run already filed.
    """
    problems = []
    for finding in merge.justine_only:
        if finding.id in recorded:
            continue
        if problem := _record(binary, config_dir, cwd, finding, "justine", project, run):
            problems.append(problem)

    his = {h.id: h for h, _ in merge.agreements}
    raised = dict(his)
    for holtz_finding, justine_finding in merge.agreements:
        raised[holtz_finding.id] = _raised(raised[holtz_finding.id], justine_finding)

    for finding_id, finding in raised.items():
        if finding == his[finding_id]:
            continue
        if problem := _record(binary, config_dir, cwd, finding, "holtz", project, run):
            problems.append(problem)
    return problems


# ── The impact graph ─────────────────────────────────────────────────────────


def _edge_key(edge: dict) -> tuple[str, str, str]:
    """Edge identity. Same nodes but a different `type` is a different edge —
    `merge-protocol.md:150` keeps both."""
    return (str(edge.get("source", "")), str(edge.get("target", "")),
            str(edge.get("type", "")))


def _edge_time(edge: dict) -> str:
    meta = edge.get("metadata") or {}
    return str(meta.get("timestamp") or meta.get("discovered") or "")


def merge_graphs(canonical: dict, other: dict) -> dict:
    """`merge-protocol.md:146`'s conflict table, applied."""
    nodes = {node_id: dict(node) for node_id, node in (canonical.get("nodes") or {}).items()}
    for node_id, incoming in (other.get("nodes") or {}).items():
        existing = nodes.get(node_id)
        if existing is None:
            nodes[node_id] = dict(incoming)
            continue
        merged = dict(existing)
        if "audit_count" in existing or "audit_count" in incoming:
            merged["audit_count"] = existing.get("audit_count", 0) + incoming.get("audit_count", 0)
        last = max(str(existing.get("last_audited", "")), str(incoming.get("last_audited", "")))
        if last:
            merged["last_audited"] = last
        nodes[node_id] = merged

    edges: dict[tuple[str, str, str], dict] = {}
    for edge in canonical.get("edges") or []:
        edges[_edge_key(edge)] = dict(edge)
    for incoming in other.get("edges") or []:
        key = _edge_key(incoming)
        existing = edges.get(key)
        if existing is None:
            edges[key] = dict(incoming)
            continue
        keep, drop = ((incoming, existing)
                      if _edge_time(incoming) > _edge_time(existing)
                      else (existing, incoming))
        merged = dict(keep)
        metadata = dict(keep.get("metadata") or {})
        notes = [str((drop.get("metadata") or {}).get("note", "")),
                 str(metadata.get("note", ""))]
        joined = " | ".join(sorted({n for n in notes if n}))
        if joined:
            metadata["note"] = joined
        if metadata:
            merged["metadata"] = metadata
        edges[key] = merged

    return {"nodes": nodes, "edges": list(edges.values())}


# ── The report ───────────────────────────────────────────────────────────────


def _blind_spot(findings: list[Finding]) -> str:
    """What one auditor missed, as the categories the other found without them.

    Deterministic by construction — `merge-protocol.md:126`'s own example is a
    category count ("missed 3 surface-level doc/drift items"), so nothing here
    needs a reader.
    """
    if not findings:
        return "nothing — every finding of the other auditor's was matched"
    counts = Counter(f.category or "uncategorised" for f in findings)
    parts = [f"{n} {category}" for category, n in counts.most_common(3)]
    return f"missed {len(findings)} item(s) — {', '.join(parts)}"


def _lines(entries: list[str]) -> str:
    return "\n".join(entries) if entries else "_none_"


def _heading(finding: Finding) -> str:
    return (f"{finding.id} — {finding.location.replace('`', '')} "
            f"({finding.category}, {finding.severity}, {finding.reachability})")


def render_pairs(pairs: list[tuple[Finding, Finding]]) -> str:
    """The pairs file: each Holtz finding, then hers at the same place.

    Hers is written out once, under the first of his it sits beside. A finding
    that names a long range is beside many, and the agent reads this whole file.
    """
    parts = [f"# Same-Place Pairs\n\n{len(pairs)} pair(s). Under each Holtz finding, "
             "the Justine findings at the same place."]
    printed: dict[str, str] = {}
    holtz_id = None
    for holtz_finding, justine_finding in pairs:
        if holtz_finding.id != holtz_id:
            holtz_id = holtz_finding.id
            parts.append(f"## {_heading(holtz_finding)}\n\n{holtz_finding.description}")
        if justine_finding.id in printed:
            parts.append(f"### {_heading(justine_finding)}\n\n"
                         f"Written out under {printed[justine_finding.id]}.")
        else:
            printed[justine_finding.id] = holtz_finding.id
            parts.append(f"### {_heading(justine_finding)}\n\n{justine_finding.description}")
    return "\n\n".join(parts) + "\n"


def render_report(merge: Merge, date: str, holtz_total: int | None = None,
                  justine_total: int | None = None, kept_apart: int = 0) -> str:
    """`merge-protocol.md:89`'s template, filled.

    Every section carries a body even at zero, because `merge_complete`'s gate
    fails an *empty* section as hard as a missing one — and the merge that
    agrees on nothing is a real merge.
    """
    if holtz_total is None:
        holtz_total = len({h.id for h, _ in merge.agreements}) + len(merge.holtz_only)
    if justine_total is None:
        justine_total = len(merge.agreements) + len(merge.justine_only)
    merged_total = holtz_total + len(merge.justine_only)

    agreement_rows = [f"- **{h.id}** ↔ **{j.id}** — `{h.location}` ({h.category})"
                      for h, j in merge.agreements]
    holtz_rows = [f"- **{f.id}** — `{f.location}` ({f.category}, {f.severity})"
                  for f in merge.holtz_only]
    justine_rows = [f"- **{f.id}** — `{f.location}` ({f.category}, {f.severity})"
                    for f in merge.justine_only]
    severity_rows = [
        f"- **{h.id}:** Holtz={h.severity}, Justine={j.severity}. Using "
        f"{h.severity if _severity_rank(h.severity) <= _severity_rank(j.severity) else j.severity}."
        for h, j in merge.severity_disagreements
    ]
    reachability_rows = [
        f"- **{h.id}:** Holtz={h.reachability}, Justine={j.reachability}. "
        f"Using {_raised(h, j).reachability}."
        for h, j in merge.reachability_disagreements
    ] + [
        f"- **{h.id}:** Holtz={h.reachability}, Justine={j.reachability}. "
        f"{h.id} is closed, so {j.id} is filed as its own finding."
        for h, j in merge.filed_apart
    ]
    candidate_rows = [f"- **{f.id}** (`{f.location}`): \"{quote}\" — review required."
                      for f, quote in merge.contradiction_candidates]

    return f"""# Adversarial Self-Play Merge Report

**Date:** {date}
**Holtz findings:** {holtz_total}
**Justine findings:** {justine_total}
**Merged total:** {merged_total}

## Agreement
{len(merge.agreements)} item(s) found by both auditors\
{f", including {len(merge.severity_disagreements)} with severity disagreements"
 if merge.severity_disagreements else ""}
{kept_apart} other pair(s) at the same place kept as two findings each

{_lines(agreement_rows)}

## Holtz-only
{len(merge.holtz_only)} item(s) — depth-first analysis

{_lines(holtz_rows)}

## Justine-only
{len(merge.justine_only)} item(s) — breadth-first analysis

{_lines(justine_rows)}

## Severity Disagreements
{len(merge.severity_disagreements)} item(s) — higher severity wins

{_lines(severity_rows)}

## Reachability Disagreements
{len(reachability_rows)} item(s) — wider reach wins

{_lines(reachability_rows)}

## Contradictions
{len(merge.contradiction_candidates)} candidate(s) — not adjudicated by the merge

{_lines(candidate_rows)}

## Blind Spot Analysis
- **Holtz's blind spots:** {_blind_spot(merge.justine_only)}
- **Justine's blind spots:** {_blind_spot(merge.holtz_only)}
"""


# ── Entrypoint ───────────────────────────────────────────────────────────────


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Merge Justine's punchlist into Holtz's ledger")
    parser.add_argument("--justine", default="docs/holtz/justine/PUNCHLIST.md",
                        help="Justine's punchlist — the only copy of her findings")
    parser.add_argument("--report", default="docs/holtz/MERGE-REPORT.md",
                        help="where to write the merge report")
    parser.add_argument("--graph", default="docs/holtz/impact-graph.json",
                        help="the canonical impact graph")
    parser.add_argument("--justine-graph", default="docs/holtz/justine/impact-graph.json",
                        help="Justine's impact graph, merged into the canonical one")
    parser.add_argument("--cwd", default=".", help="target project directory")
    parser.add_argument("--pairs", action="store_true",
                        help=f"write the same-place pairs to {PAIRS_FILE} beside the "
                             "punchlist, and nothing else")
    parser.add_argument("--same", nargs="+", metavar="BH-NNN:BJ-NNN",
                        help=f"the pairs that are one bug, or `{NO_PAIR}`")
    parser.add_argument("--dry-run", action="store_true",
                        help="classify and report without writing the ledger")
    return parser


def _merge_graph_files(cwd: str, canonical_path: str, other_path: str) -> str:
    """Fold Justine's graph into the canonical one. Returns "" or a problem."""
    canonical_full = os.path.join(cwd, canonical_path)
    other_full = os.path.join(cwd, other_path)
    if not os.path.exists(other_full):
        return ""
    try:
        with open(other_full, encoding="utf-8") as fh:
            other = json.load(fh)
        canonical: dict = {"nodes": {}, "edges": []}
        if os.path.exists(canonical_full):
            with open(canonical_full, encoding="utf-8") as fh:
                canonical = json.load(fh)
        merged = merge_graphs(canonical, other)
        with open(canonical_full, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(merged, indent=2) + "\n")
    except (OSError, json.JSONDecodeError, AttributeError) as exc:
        return f"impact graph not merged: {exc}"
    return ""


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cwd = os.path.abspath(args.cwd)

    justine_path = args.justine if os.path.isabs(args.justine) else os.path.join(cwd, args.justine)
    if not os.path.exists(justine_path):
        print(f"FAIL: {justine_path} does not exist — nothing to merge.", file=sys.stderr)
        return 1

    binary, config_dir, problem = sahjhan_target(cwd)
    if binary is None or config_dir is None:
        print(f"FAIL: cannot reach the ledger — {problem}", file=sys.stderr)
        return 1

    board, problem = holtz_findings(binary, config_dir, cwd)
    if problem:
        print(f"FAIL: {problem}", file=sys.stderr)
        return 1
    justine = justine_findings(justine_path)
    if not justine:
        print(f"FAIL: no items parsed from {justine_path}.", file=sys.stderr)
        return 1

    # A run the ledger partly refused is run again, and the board then holds
    # hers too. Those are neither his nor still owed.
    recorded = {f.id for f in board} & {f.id for f in justine}
    holtz = [f for f in board if f.id not in recorded]

    pairs = same_place_pairs(holtz, [f for f in justine if f.id not in recorded], cwd)
    pairs_path = os.path.join(os.path.dirname(justine_path), PAIRS_FILE)
    if args.pairs:
        with open(pairs_path, "w", encoding="utf-8") as fh:
            fh.write(render_pairs(pairs))
        print(f"{len(pairs)} pair(s) at the same place, in {pairs_path}")
        return 0

    if args.same is None and pairs:
        print(f"FAIL: {len(pairs)} pair(s) are at the same place and nothing says which "
              f"are one bug. Run with --pairs, read {pairs_path}, then run with "
              f"--same BH-NNN:BJ-NNN ... naming those, or --same {NO_PAIR}.",
              file=sys.stderr)
        return 1
    names = [] if args.same in (None, [NO_PAIR]) else args.same
    # An earlier run can have filed hers apart from a closed finding of his, and
    # the agent repeats that name with the rest.
    settled = [name for name in names if name.partition(":")[2] in recorded]
    for name in settled:
        print(f"NOTE: {name} stays two findings — {name.partition(':')[2]} is "
              "already on the ledger.", file=sys.stderr)
    same, problems = named_pairs([n for n in names if n not in settled], pairs)
    if problems:
        print("FAIL: nothing recorded — --same names what it cannot:", file=sys.stderr)
        for entry in problems:
            print(f"  {entry}", file=sys.stderr)
        return 1
    merge = classify(holtz, justine, same)

    if not args.dry_run:
        context, problem = run_context(binary, config_dir, cwd)
        if context is None:
            print(f"FAIL: {problem}", file=sys.stderr)
            return 1
        problems = apply_merge(binary, config_dir, cwd, merge, *context, recorded)
        if problems:
            print("FAIL: the ledger refused " + str(len(problems)) + " filing(s):",
                  file=sys.stderr)
            for entry in problems:
                print(f"  {entry}", file=sys.stderr)
            return 1
        if graph_problem := _merge_graph_files(cwd, args.graph, args.justine_graph):
            print(f"WARN: {graph_problem}", file=sys.stderr)

    report_path = args.report if os.path.isabs(args.report) else os.path.join(cwd, args.report)
    os.makedirs(os.path.dirname(report_path) or ".", exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write(render_report(merge, date.today().isoformat(),
                               holtz_total=len(holtz), justine_total=len(justine),
                               kept_apart=len(pairs) - len(merge.agreements)))

    print(
        f"merged: {len(merge.agreements)} agreement(s), "
        f"{len(merge.holtz_only)} Holtz-only, {len(merge.justine_only)} Justine-only, "
        f"{len(merge.severity_disagreements)} severity disagreement(s), "
        f"{len(merge.reachability_disagreements) + len(merge.filed_apart)} "
        "reachability disagreement(s)",
        file=sys.stderr,
    )
    if merge.contradiction_candidates:
        print(
            f"\n{len(merge.contradiction_candidates)} contradiction candidate(s) — "
            f"adjudicate each and rewrite the Contradictions section of {args.report}:",
            file=sys.stderr,
        )
        for finding, quote in merge.contradiction_candidates:
            print(f"  {finding.id} ({finding.location}): {quote}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
