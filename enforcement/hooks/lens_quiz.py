#!/usr/bin/env python3
"""SubagentStop lens quiz hook — three-phase gate for lens sweep subagents.

Phase 1: Evidence check — verifies real file reads and lens keywords.
Phase 2: Quiz — poses 5 multiple-choice questions from quiz bank.
Phase 3: Score — grades answers, allows on >=4/5 or after 3 failures.

Non-lens subagents (no LENS: prefix in last_assistant_message) pass through.
Degrades gracefully if sahjhan binary or quiz bank is unavailable.
"""
from __future__ import annotations

import ast
import contextlib
import hashlib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))

from _common import (  # noqa: E402
    audit_data_dir,
    exit_stop_allow,
    exit_stop_block,
    mask_fenced_blocks,
    project_name,
    read_event,
    record_authed_event,
    resolve_config_dir,
)
from _resolve import ensure_sahjhan  # noqa: E402
from lens_evidence import (  # noqa: E402
    check_artifact,
    check_transcript,
    parse_transcript_jsonl,
)
from quiz_vault import read_quiz_bank_safe  # noqa: E402

# ── Constants ──

MAX_QUIZ_ATTEMPTS = 3
PASS_THRESHOLD = {5: 4, 4: 3, 3: 3, 2: 2, 1: 1}  # questions -> min correct
MAX_STALE_QUESTIONS = 2  # if more than this are stale, quiz is invalid


def _stale_bank_message(lens: str, stale: int, total: int) -> str:
    """Fail-closed message when the locked bank no longer fits the source.

    The bank is generated from the impact graph during recon and locked at
    recon_complete (the vault key is writable only in recon). If fix commits
    later change the anchored source so that >MAX_STALE_QUESTIONS questions for
    a lens go stale, the quiz can't be validly posed and can't be regenerated
    in-place. The recoveries are: escalate the lens for human review
    (record quiz_exhausted_resolved), or start a fresh run so recon rebuilds
    the bank against the current source.
    """
    return (
        f"Quiz bank stale for lens '{lens}': {stale}/{total} questions anchor to "
        f"source that changed since recon. The bank is graph-derived during recon "
        f"and locked at recon_complete — it cannot be regenerated in place. Either "
        f"escalate this lens for human review (quiz_exhausted_resolved) or start a "
        f"fresh run so recon rebuilds the bank. See references/phase-recon.md "
        f"(Quiz bank generation)."
    )

# ── Pure functions (tested directly) ──

_LENS_PREFIX_RE = re.compile(r"^LENS:\s*(\S+)", re.MULTILINE)
_ANSWERS_RE = re.compile(
    r"^LENS:\s*(\S+)\s+ANSWERS:\s*([A-Da-d](?:\s*,\s*[A-Da-d])*)",
    re.MULTILINE,
)


def resolve_transcript_path(event: dict) -> str | None:
    """Return the subagent transcript path from a SubagentStop event.

    Defect B (#73): prefer the subagent's own transcript
    (``agent_transcript_path``, sent by CC versions that split it out) and
    fall back to the parent ``transcript_path`` — a documented common hook
    field — so the read-count evidence check still has a transcript to parse
    on versions that omit ``agent_transcript_path`` instead of silently
    degrading to ``min_reads=0``. Returns None when neither field is present.
    """
    return event.get("agent_transcript_path") or event.get("transcript_path")


def parse_lens_name(message: str) -> str | None:
    """Extract lens name from LENS: prefix in message."""
    m = _LENS_PREFIX_RE.search(message)
    return m.group(1) if m else None


def parse_answers(message: str) -> tuple[str, list[str]] | None:
    """Extract (lens_name, [answers]) from 'LENS: <name> ANSWERS: A,B,C,D,A'.

    Returns None if format doesn't match.
    """
    m = _ANSWERS_RE.search(message)
    if not m:
        return None
    lens = m.group(1)
    raw = m.group(2)
    answers = [a.strip().upper() for a in raw.split(",") if a.strip()]
    if not answers or len(answers) > 5:
        return None
    return (lens, answers)


def select_questions(bank: list[dict], lens: str) -> list[dict]:
    """Select up to 5 deterministic questions for a given lens from the bank.

    Uses a seeded RNG so the same questions are selected on both the pose
    and score invocations within a single session (same bank + lens).
    """
    import random
    matching = [q for q in bank if q.get("lens") == lens]
    if len(matching) <= 5:
        return matching
    # Sort by question text for stable ordering before sampling
    matching.sort(key=lambda q: q.get("q", ""))
    rng = random.Random(f"{lens}:{len(matching)}")
    return rng.sample(matching, 5)


def format_quiz_questions(questions: list[dict], lens: str) -> str:
    """Format quiz questions into compact block text.

    Output:
        Quiz. Format: LENS: error-propagation ANSWERS: A,B,C,D,A
        Q1: primer.py L56 catches? A) OSError,TimeoutExpired B) ...
        Q2: ...
    """
    lines = [f"Quiz. Format: LENS: {lens} ANSWERS: A,B,C,D,A"]
    for i, q in enumerate(questions, 1):
        opts = q["opts"]
        opt_str = " ".join(
            f"{chr(65 + j)}) {opts[j]}" for j in range(len(opts))
        )
        lines.append(f"Q{i}: {q['q']} {opt_str}")
    return "\n".join(lines)


def questions_hash(questions: list[dict]) -> str:
    """Stable SHA-256 hash of question content for ledger event."""
    payload = json.dumps(
        [{"q": q["q"], "a": q["a"]} for q in questions],
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def _python_symbol(content: str, symbol: str) -> str | None:
    """The source of a function, class or assigned name, as Python's parser bounds
    it, or None if this is not Python or has no such symbol."""
    try:
        node: ast.AST = ast.parse(content)
    except (SyntaxError, ValueError):
        return None
    for name in symbol.split("."):
        for child in ast.walk(node):
            if child is node:
                continue
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                named = child.name == name
            elif isinstance(child, (ast.Assign, ast.AnnAssign)):
                targets = child.targets if isinstance(child, ast.Assign) else [child.target]
                named = any(isinstance(t, ast.Name) and t.id == name for t in targets)
            else:
                named = False
            if named:
                node = child
                break
        else:
            return None
    return ast.get_source_segment(content, node)


def _extract_symbol_body(file_content: str, symbol: str) -> str | None:
    """Extract the body of a function/class/constant from file content by symbol name.

    Handles 'ClassName.method', 'function_name', and 'CONSTANT_NAME'.
    Returns the relevant source region as a string, or None if not found.
    Indentation bounds it only where Python's parser cannot read the file.
    """
    parsed = _python_symbol(file_content, symbol)
    if parsed is not None:
        return parsed

    lines = file_content.split("\n")

    # For dotted symbols like ClassName.method, search for 'def method' inside 'class ClassName'
    if "." in symbol:
        class_name, method_name = symbol.split(".", 1)
        class_pattern = re.compile(rf"^class\s+{re.escape(class_name)}\b")
        method_pattern = re.compile(rf"^\s+(?:async\s+)?def\s+{re.escape(method_name)}\b")
        in_class = False
        method_start = None
        for i, line in enumerate(lines):
            if class_pattern.match(line):
                in_class = True
            elif in_class and method_pattern.match(line):
                method_start = i
                break
            elif in_class and re.match(r"^class\s", line):
                in_class = False  # left the class
        if method_start is not None:
            return _extract_def_body(lines, method_start)
        return None

    # For UPPER_CASE names or _UPPER_CASE, treat as constants/attributes
    if re.match(r"^_?[A-Z][A-Z_0-9]+$", symbol):
        pattern = re.compile(rf"^\s*{re.escape(symbol)}\s*=")
        for i, line in enumerate(lines):
            if pattern.match(line):
                start = max(0, i - 2)
                end = min(len(lines), i + 6)
                return "\n".join(lines[start:end])

    # For function/class names (including async def)
    pattern = re.compile(rf"^(?:async\s+)?(?:def|class)\s+{re.escape(symbol)}\b")
    for i, line in enumerate(lines):
        if pattern.match(line):
            return _extract_def_body(lines, i)

    return None


def _extract_def_body(lines: list[str], start: int) -> str:
    """Extract a function/class body starting at the def/class line."""
    if start >= len(lines):
        return ""
    # Get indentation of the def line
    def_line = lines[start]
    def_indent = len(def_line) - len(def_line.lstrip())
    body_lines = [def_line]
    for line in lines[start + 1:]:
        stripped = line.strip()
        if not stripped:
            body_lines.append(line)
            continue
        line_indent = len(line) - len(line.lstrip())
        if line_indent <= def_indent:
            break  # dedented past the function — done
        body_lines.append(line)
    return "\n".join(body_lines)


def verify_answer_freshness(
    question: dict, cwd: str
) -> bool:
    """Check if a quiz question's source symbol still contains the expected answer.

    Source format: 'file.py::symbol_name' (symbol-anchored, survives line shifts)
    or legacy 'file.py:line_no' (line-anchored, deprecated).

    Returns True if the answer is still valid (or if we can't verify).
    Returns False if the source has changed and the answer is stale.
    """
    source = question.get("source", "")
    if not source:
        return True

    # Symbol-anchored format: file.py::symbol
    if "::" in source:
        filepath_part, symbol = source.split("::", 1)
        filepath = os.path.join(cwd, filepath_part)
        if not os.path.isfile(filepath):
            return False
        try:
            with open(filepath, encoding="utf-8") as f:
                content = f.read()
        except OSError:
            return True
        body = _extract_symbol_body(content, symbol)
        if body is None:
            return False  # symbol no longer exists
        return _check_answer_in_text(question, body)

    # Legacy line-anchored format: file.py:line_no
    if ":" not in source:
        return True

    parts = source.rsplit(":", 1)
    filepath = os.path.join(cwd, parts[0])
    if not os.path.isfile(filepath):
        return False

    try:
        line_no = int(parts[1])
    except ValueError:
        return True

    try:
        with open(filepath, encoding="utf-8") as f:
            file_lines = f.readlines()
    except OSError:
        return True

    start = max(0, (line_no - 1) - 3)
    end = min(len(file_lines), (line_no - 1) + 4)
    window = "".join(file_lines[start:end])
    return _check_answer_in_text(question, window)


def _check_answer_in_text(question: dict, text: str) -> bool:
    """Check if the code that decides the answer is still in the given text.

    A staged question carries that code as ``evidence``, one or more verbatim
    pieces of it, compared without regard to whitespace. The answer itself is not
    looked for: a question whose answer can be found in the source as text can be
    guessed by someone who has not read it. A question with no evidence, which only
    a bank file has, is checked by its answer's keywords.
    """
    evidence = question.get("evidence")
    if evidence:
        flat = " ".join(text.split())
        return all(" ".join(str(piece).split()) in flat for piece in evidence)

    answer_key = question.get("a", "")
    if not answer_key or len(answer_key) != 1:
        return False
    answer_idx = ord(answer_key) - ord("A")
    if answer_idx < 0 or answer_idx >= len(question.get("opts", [])):
        return True

    answer_text = question["opts"][answer_idx].lower()
    text_lower = text.lower()

    # Split on commas and common connectors so "tempfile + os.replace" becomes
    # ["tempfile", "os.replace"] rather than one unsplittable phrase.
    answer_parts = re.split(r"[,+/&]|\band\b|\bor\b|\bvia\b|\bthen\b", answer_text)
    answer_parts = [p.strip() for p in answer_parts if p.strip()]
    if not answer_parts:
        return False
    if all(len(p) < 3 for p in answer_parts):
        return all(part in text_lower for part in answer_parts)
    long_parts = [p for p in answer_parts if len(p) >= 3]
    return bool(long_parts) and any(part in text_lower for part in long_parts)


def score_answers(
    questions: list[dict],
    answers: list[str],
    cwd: str,
) -> tuple[int, int]:
    """Score answers against quiz bank with staleness check.

    Returns (correct, total) where total may be < len(questions) if
    stale questions were dropped.  Returns (-1, -1) on count mismatch
    (distinguishable from all-stale which returns (0, 0)).
    """
    correct = 0
    total = 0
    if len(questions) != len(answers):
        return -1, -1  # unevaluable: count mismatch
    for q, given in zip(questions, answers, strict=True):
        if not verify_answer_freshness(q, cwd):
            continue  # drop stale question
        total += 1
        if given.upper() == q["a"].upper():
            correct += 1
    return correct, total


# ── Sahjhan interaction helpers ──


def _run_sahjhan(
    binary: str,
    config_dir: str,
    cwd: str,
    args: list[str],
) -> subprocess.CompletedProcess[str] | None:
    """Run a sahjhan command, returning None on any failure."""
    cmd = [binary, "--config-dir", config_dir]
    cmd.extend(args)
    with contextlib.suppress(OSError, subprocess.TimeoutExpired):
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=5,
            cwd=cwd,
        )
    return None


def _get_run_number(cwd: str) -> str:
    """Get current run number from sahjhan active-ledger marker."""
    active_file = os.path.join(audit_data_dir(cwd), "active-ledger")
    try:
        with open(active_file, encoding="utf-8") as f:
            return f.read().strip().replace("run-", "") or "0"
    except OSError:
        return "0"


def _query_events(
    binary: str,
    config_dir: str,
    cwd: str,
    event_type: str,
    perspective: str,
) -> list[dict]:
    """Query sahjhan for events of a given type and perspective."""
    result = _run_sahjhan(
        binary, config_dir, cwd,
        ["query", "--type", event_type, "--field", f"perspective={perspective}", "--json"],
    )
    if result and result.returncode == 0:
        with contextlib.suppress(json.JSONDecodeError):
            return json.loads(result.stdout)
    return []


def _last_seq(events: list[dict]) -> int:
    """Where on the ledger the latest of these is, or -1 if there is none."""
    return max((int(e["seq"]) for e in events), default=-1)


# ── Main hook logic ──


def main() -> None:
    event = read_event()
    message = event.get("last_assistant_message", "")

    # BH-008 run 28: mask fenced blocks before regex matching (PAT-001)
    # Prevents LENS: prefix inside code blocks from triggering the quiz gate
    masked_message = mask_fenced_blocks(message)

    # Non-lens subagents pass through
    lens = parse_lens_name(masked_message)
    if not lens:
        exit_stop_allow()
    assert lens is not None  # for mypy: exit_stop_allow calls sys.exit

    # Setup
    cwd = event.get("cwd", os.getcwd())
    binary = ensure_sahjhan()
    config_dir, _ = resolve_config_dir(cwd)

    # Graceful degradation: no binary → allow
    if binary is None:
        exit_stop_allow()

    run = _get_run_number(cwd)

    # Common fields for all events
    base_fields = {
        "project": project_name(cwd),
        "run": run,
        "auditor": "holtz",
        "perspective": lens,
    }

    # ── Phase 1: Evidence check ──

    # Defect B (#73): resolve the transcript path robustly across CC versions.
    # last_assistant_message (read above) is the guaranteed source of the
    # subagent's final text per the CC hook docs; the transcript is only used
    # for the read-count evidence check.
    transcript_path = resolve_transcript_path(event)
    transcript_available = bool(transcript_path and os.path.isfile(transcript_path))
    if transcript_available:
        events_list = parse_transcript_jsonl(transcript_path)
        # BH-016: check_transcript counts reads from session-JSONL format
        # (nested message.content blocks with tool_use entries). If the transcript
        # is in flat hook-event format (tool_name at top level), check_transcript
        # cannot parse it — degrade to min_reads=0 to avoid permanent blocking.
        # Session-JSONL format (no top-level tool_name) IS processable — keep it.
        has_flat_events = any("tool_name" in e for e in events_list)
        if has_flat_events:
            transcript_available = False
            events_list = [{"type": "assistant", "content": message}]
    else:
        # Degrade: synthesize minimal events from last_assistant_message.
        # In this mode we cannot verify file reads, so min_reads is set to 0
        # to avoid permanently blocking subagents whose transcript is unavailable.
        events_list = [{"type": "assistant", "content": message}]

    # Read the quiz bank from the daemon vault. It was populated during recon by
    # the trusted courier (quiz_capture.py) from graph-derived questions and is
    # readable only in the sweep states (enforcement/vault.toml). read_quiz_bank_safe
    # returns [] if the daemon is unreachable or the bank was never generated —
    # graceful degradation, not the #73 silent no-op (which was an always-empty
    # vault because nothing ever wrote it).
    # A question staged after the bank was finalized never met the blind check.
    bank: list[dict] = [q for q in read_quiz_bank_safe(cwd) if q.get("checked")]

    questions = select_questions(bank, lens)
    keywords = []
    for q in questions:
        keywords.extend(q.get("keywords", []))
    keywords = list(set(keywords)) if keywords else [lens]

    # When transcript is unavailable, skip the read_count gate — we cannot
    # observe tool calls, so penalising for them inverts graceful degradation.
    min_reads = 5 if transcript_available else 0
    # A report handed back through a tool is not in the transcript as text.
    events_list.append({"type": "assistant", "content": message})
    evidence = check_transcript(events_list, keywords=keywords, lens=lens, min_reads=min_reads)
    if not evidence["pass"]:
        exit_stop_block(evidence["reason"])

    # Also check artifact if transcript was available
    artifact_path = os.path.join(cwd, "docs", "holtz", "audit", f"lens-{lens}.md")
    artifact = check_artifact(artifact_path)
    if not artifact["pass"]:
        exit_stop_block(artifact["reason"])

    # ── Phase 2 & 3: Quiz flow ──

    # Graceful degradation: no quiz bank → allow (evidence check was enough).
    # With the vault now populated at prime time this only triggers when the
    # daemon is genuinely unreachable — the intended degradation path, not the
    # #73 silent no-op (which was an *always*-empty vault).
    if not questions:
        exit_stop_allow()

    # Defect C (#73): refuse to pose a quiz this project cannot answer. When the
    # bank's questions for this lens reference source absent from the target
    # (e.g. the holtz-self default bank against an external project), every
    # question is stale — posing it yields an unpassable quiz and an unreachable
    # convergence. Fail closed with an actionable regeneration path instead.
    fresh = sum(1 for q in questions if verify_answer_freshness(q, cwd))
    if fresh < len(questions) - MAX_STALE_QUESTIONS:
        exit_stop_block(_stale_bank_message(lens, len(questions) - fresh, len(questions)))

    posed_events = _query_events(
        binary, config_dir, cwd, "quiz_posed", lens
    )
    answered_events = _query_events(
        binary, config_dir, cwd, "quiz_answered", lens
    )

    # Use masked_message for PAT-001 defense (BH-008)
    parsed = parse_answers(masked_message)
    if not posed_events or not parsed:
        # Phase 2: Pose the quiz. A message without answers comes from an agent
        # that has not seen the questions, whatever an earlier sweep was asked.
        qhash = questions_hash(questions)
        with contextlib.suppress(OSError, subprocess.TimeoutExpired):
            record_authed_event("quiz_posed", {
                **base_fields, "questions_hash": qhash
            }, cwd)
        quiz_text = format_quiz_questions(questions, lens)
        exit_stop_block(quiz_text)

    # Phase 3: Score answers
    assert parsed is not None  # for mypy: exit_stop_block calls sys.exit
    # BH-009 run 28: verify lens name consistency between parsers
    parsed_lens, given_answers = parsed
    if parsed_lens != lens:
        exit_stop_block(
            f"Lens mismatch: header says '{lens}' but answer line says '{parsed_lens}'. "
            f"Use: LENS: {lens} ANSWERS: A,B,C,D,A"
        )
    correct, total = score_answers(questions, given_answers, cwd)

    # Answer count mismatch: score_answers returns (-1, -1)
    if correct == -1:
        exit_stop_block(
            f"Answer count mismatch: got {len(given_answers)} answers for "
            f"{len(questions)} questions. Provide exactly {len(questions)} answers."
        )

    # Check staleness — also handle total=0 (all questions stale)
    if total == 0 or total < len(questions) - MAX_STALE_QUESTIONS:
        exit_stop_block(_stale_bank_message(lens, len(questions) - total, len(questions)))

    threshold = PASS_THRESHOLD.get(total, max(1, total - 1))

    if correct >= threshold:
        # IDP-001: Guard against duplicate quiz_answered on hook retry
        if _last_seq(answered_events) < _last_seq(posed_events):
            with contextlib.suppress(OSError, subprocess.TimeoutExpired):
                record_authed_event("quiz_answered", {
                    **base_fields,
                    "score": f"{correct}/{total}",
                    "pass": "true",
                }, cwd)
        exit_stop_allow()

    # Failed — count the attempts since the lens last passed, plus this one
    failed_events = _query_events(
        binary, config_dir, cwd, "quiz_failed", lens
    )
    passed_at = _last_seq(answered_events)
    attempt = sum(1 for e in failed_events if int(e["seq"]) > passed_at) + 1

    with contextlib.suppress(OSError, subprocess.TimeoutExpired):
        record_authed_event("quiz_failed", {
            **base_fields, "score": f"{correct}/{total}"
        }, cwd)

    if attempt >= MAX_QUIZ_ATTEMPTS:
        with contextlib.suppress(OSError, subprocess.TimeoutExpired):
            record_authed_event("quiz_exhausted", {
                **base_fields
            }, cwd)
        exit_stop_allow()

    exit_stop_block(
        f"{correct}/{total}. Rejected. Read the code. "
        f"(attempt {attempt}/{MAX_QUIZ_ATTEMPTS})"
    )


if __name__ == "__main__":
    main()
