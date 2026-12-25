#!/usr/bin/env python3
"""SubagentStop hook: drop the lens-quiz questions that can be guessed.

``agents/quiz-blind-reader.md`` is an agent with no tools. Each time it stops,
this hook hands it a batch of the staged questions nobody has checked, then
grades the batch. A question it gets right can be answered without reading the
code, so it leaves the bank; the rest are marked ``checked``.
``quiz_capture.py`` finalizes a bank only when ``bank_status`` calls it ready.

Two limits of the host shape the exchange, measured on Claude Code 2.1.358:

- A block reason of 30 KB reaches the agent whole. One of 60 KB is cut, and its
  full text is saved under the session's ``tool-results/``, where the
  orchestrator could read the questions. ``MAX_BATCH_CHARS`` stays well below.
- The host ends an agent at its 9th stop in a row that a hook blocks. A bank
  that needs more leaves questions unchecked, and the next reader takes them.

The questions reach only the reader's own transcript, which ``holtz-start``
denies the agent's reads of. The ledger and the reader's last line get counts.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from typing import NoReturn

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
)

from _ledger_query import query_ledger, sahjhan_target  # noqa: E402

from _common import (  # noqa: E402
    exit_stop_allow,
    exit_stop_block,
    get_run_number,
    read_event,
    record_authed_event,
)
from _protocol_cache import read_perspectives  # noqa: E402
from lens_evidence import parse_transcript_jsonl  # noqa: E402
from quiz_vault import read_or_empty, store_quiz_bank  # noqa: E402

BLIND_READER = "holtz:quiz-blind-reader"

#: What ``lens_quiz.py`` poses. A lens holding fewer is short.
QUESTIONS_PER_LENS = 5

#: After this many blind checks a short lens is accepted, so recon ends.
MAX_BLIND_CHECKS = 3

MAX_BATCH_CHARS = 20_000

#: Opens the line the reader ends with. It must not read as a sweep's `LENS:`.
REPORT = "BLIND CHECK:"


def blind_checks_done(cwd: str) -> int:
    """How many blind checks this run has finished: the ones that left nothing
    unchecked. 0 when the ledger cannot be read."""
    binary, config_dir, _ = sahjhan_target(cwd)
    if binary is None or config_dir is None:
        return 0
    rows, _ = query_ledger(
        binary, config_dir, cwd,
        "SELECT count(*) AS n FROM events WHERE type='quiz_blind_check' AND unchecked='0'",
    )
    return int(rows[0].get("n") or 0) if rows else 0


def bank_status(bank: list[dict], checks: int) -> tuple[bool, str]:
    """Whether the bank can be finalized after ``checks`` blind checks, and the
    sentence that says so or says what it still needs.

    A lens with no question is never accepted: ``set complete perspective`` wants
    a passed quiz, so that lens could not complete.
    """
    unchecked = sum(1 for q in bank if not q.get("checked"))
    if unchecked:
        return False, (
            f"{unchecked} questions have not been through the blind check. "
            f"Dispatch the {BLIND_READER} agent."
        )
    held = {lens: 0 for lens in read_perspectives()}
    for q in bank:
        if q.get("lens") in held:
            held[q["lens"]] += 1
    short = {lens: n for lens, n in held.items() if n < QUESTIONS_PER_LENS}
    owed = {lens: n for lens, n in short.items() if n == 0 or checks < MAX_BLIND_CHECKS}
    if owed:
        wants = ", ".join(f"{lens} {QUESTIONS_PER_LENS - n}" for lens, n in owed.items())
        return False, (
            f"More questions are needed: {wants}. Stage that many new ones, then "
            f"dispatch the {BLIND_READER} agent again."
        )
    if short:
        has = ", ".join(f"{lens} {n}" for lens, n in short.items())
        return True, (
            f"Ready to finalize after {checks} checks, with fewer than "
            f"{QUESTIONS_PER_LENS} questions for: {has}."
        )
    return True, "Ready to finalize."


def format_question(number: int, question: dict) -> str:
    opts = " ".join(f"{chr(65 + i)}) {opt}" for i, opt in enumerate(question["opts"]))
    return f"{number}. {question['q']} {opts}"


def next_batch(bank: list[dict]) -> list[int]:
    """Positions of the first unchecked questions that fit in one block."""
    batch: list[int] = []
    size = 0
    for at, question in enumerate(bank):
        if question.get("checked"):
            continue
        size += len(format_question(len(batch) + 1, question)) + 1
        if batch and size > MAX_BATCH_CHARS:
            break
        batch.append(at)
    return batch


def batch_token(questions: list[dict]) -> str:
    """Names a batch, so answers to another one are not graded against it.

    The right letters are left out: the reader sees the token.
    """
    shown = json.dumps([[q["q"], q["opts"]] for q in questions])
    return hashlib.sha256(shown.encode()).hexdigest()[:8]


def format_batch(questions: list[dict]) -> str:
    lines = [
        f"Answer all {len(questions)} questions, one letter each. Reply with one line:",
        f"ANSWERS {batch_token(questions)}: 1A 2C 3B ...",
        "",
    ]
    lines.extend(format_question(i, q) for i, q in enumerate(questions, 1))
    return "\n".join(lines)


def parse_batch_answers(message: str, questions: list[dict]) -> list[str] | None:
    """One letter per question, or None unless this batch is answered in full.

    An unanswered question would be kept as if it could not be guessed.
    """
    _, header, rest = message.rpartition(f"ANSWERS {batch_token(questions)}:")
    if not header:
        return None
    given = {int(n): letter for n, letter in re.findall(r"(\d+)\W{0,5}([A-D])\b", rest)}
    if set(given) != set(range(1, len(questions) + 1)):
        return None
    return [given[n] for n in sorted(given)]


def grade(
    bank: list[dict], batch: list[int], answers: list[str], last_check: bool
) -> tuple[list[dict], int]:
    """The bank without the questions answered right, and how many those were.

    On the last check a lens left with nothing keeps the ones it had. A lens
    with no question can never complete, so dropping them would end the run.
    """
    guessed = {at for at, letter in zip(batch, answers, strict=True) if bank[at]["a"] == letter}
    survivors = {q.get("lens") for at, q in enumerate(bank) if at not in guessed}
    graded = []
    for at, question in enumerate(bank):
        if at in guessed and not (last_check and question.get("lens") not in survivors):
            continue
        graded.append({**question, "checked": True} if at in batch else question)
    return graded, len(guessed)


def used_a_tool(transcript_path: str | None) -> bool:
    """Whether the reader called anything but the tool it reports with, which the
    host gives a subagent in auto mode even when its frontmatter says none."""
    if not transcript_path or not os.path.isfile(transcript_path):
        return False
    return any(
        isinstance(block, dict) and block.get("type") == "tool_use"
        and block.get("name") != "SubagentHandback"
        for entry in parse_transcript_jsonl(transcript_path)
        if entry.get("type") == "assistant"
        for block in entry.get("message", {}).get("content", [])
    )


def end_with(sentence: str) -> NoReturn:
    exit_stop_block(f"End with exactly this line:\n{REPORT} {sentence}")
    raise AssertionError("unreachable")  # exit_stop_block exits


def main() -> None:
    event = read_event()
    agent = str(event.get("agent_type") or "").rsplit(":", 1)[-1]
    message = event.get("last_assistant_message") or ""
    if agent != BLIND_READER.rsplit(":", 1)[-1] or REPORT in message:
        exit_stop_allow()

    if used_a_tool(event.get("agent_transcript_path")):
        end_with("stopped. This reader used a tool, so its answers are not guesses.")

    cwd = event.get("cwd") or os.getcwd()
    try:
        bank = read_or_empty(cwd)
        batch = next_batch(bank)
        questions = [bank[at] for at in batch]
        answers = parse_batch_answers(message, questions) if batch else None
        if answers is None:
            if batch:
                exit_stop_block(format_batch(questions))
            end_with(bank_status(bank, blind_checks_done(cwd))[1])
        assert answers is not None  # end_with exits

        checks = blind_checks_done(cwd) + 1
        bank, guessed = grade(bank, batch, answers, checks >= MAX_BLIND_CHECKS)
        store_quiz_bank(bank, cwd)
        rest = next_batch(bank)
        record_authed_event("quiz_blind_check", {
            "project": os.path.basename(os.path.normpath(cwd)) or "project",
            "run": get_run_number(cwd),
            "auditor": "holtz",
            "asked": str(len(batch)),
            "guessed": str(guessed),
            "unchecked": str(sum(1 for q in bank if not q.get("checked"))),
        }, cwd)
    except (OSError, RuntimeError, KeyError, ValueError) as exc:
        end_with(f"stopped. {exc}")

    if rest:
        exit_stop_block(format_batch([bank[at] for at in rest]))
    end_with(bank_status(bank, checks)[1])


if __name__ == "__main__":
    main()
