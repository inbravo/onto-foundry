"""
Benchmark the agent on the golden questions, with and without the ontology.

Description:
    Two conditions answer the same questions with the same model:
      schema    tables, columns, joins and category values
      ontology  the same, plus business definitions, rules and measures
    A question is correct when the agent's last query returns the golden rows.
    The written answer is scored separately, because a model can run the right
    query and then misquote its result.
    Accuracy, tokens and time are written to results.md and results.json.

Usage:
    python ecommerce/order-management/05-benchmark/run_benchmark.py
    python ecommerce/order-management/05-benchmark/run_benchmark.py --model llama3.1
    python ecommerce/order-management/05-benchmark/run_benchmark.py --ids Q06,Q11

Call flow:
    check_golden(con, questions)   the golden SQL still gives the stored answers
    for each condition, for each question:
        agent.ask() -> matches(expected, rows)
    write_results()
"""
# ─────────────────────────────────────────────────────
# Author   : Amit Dixit
# GitHub   : https://github.com/inbravo
# Web      : https://inbravo.github.io
# LinkedIn : https://www.linkedin.com/in/inbravo/
# ─────────────────────────────────────────────────────
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from datetime import date
from pathlib import Path

HERE    = Path(__file__).resolve().parent
EXAMPLE = HERE.parent

sys.path.insert(0, str(EXAMPLE / "04-agent-query"))
import agent  # noqa: E402  (sets up logging and the model path)
from context import load_graph, render  # noqa: E402
from model import connect  # noqa: E402

log = logging.getLogger("ontology.ecommerce.benchmark")

QUESTIONS  = HERE / "golden_questions.json"
CONDITIONS = ("schema", "ontology")


# ── scoring ───────────────────────────────────────────────────────────────────

def _parts(row: list) -> tuple[list[float], set[str]]:
    """Split a result row into its numbers and its words."""
    numbers, words = [], set()
    for value in row:
        if isinstance(value, (bool, str)) or value is None:
            words.update(str(value).lower().split())
        else:
            numbers.append(float(value))
    return numbers, words


def _row_matches(expected: list, actual: list) -> bool:
    want_numbers, want_words = _parts(expected)
    have_numbers, have_words = _parts(actual)
    return want_words <= have_words and all(
        any(abs(w - h) <= 0.01 for h in have_numbers) for w in want_numbers
    )


def matches(expected: list[list], actual: list[list]) -> bool:
    """
    True when both have the same number of rows and every expected row is found.
    Extra columns are allowed; extra rows are not.
    """
    if len(expected) != len(actual):
        return False
    remaining = list(actual)
    for row in expected:
        found = next((i for i, other in enumerate(remaining) if _row_matches(row, other)), None)
        if found is None:
            return False
        remaining.pop(found)
    return True


def stated(expected: list[list], text: str) -> bool:
    """True when every golden value appears in the written answer."""
    numbers = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]
    for row in expected:
        for value in row:
            if isinstance(value, str):
                if value.lower() not in text.lower():
                    return False
            elif not any(abs(value - n) <= 0.5 for n in numbers):
                return False
    return True


def check_golden(con, questions: list[dict]) -> None:
    """Stop if a golden query no longer gives its stored answer."""
    stale = [q["id"] for q in questions
             if not matches(q["expected"], [list(r) for r in con.execute(q["sql"]).fetchall()])]
    if stale:
        log.error("Golden answers do not match the data for: %s", ", ".join(stale))
        sys.exit(1)
    log.info("Golden answers verified for %d questions", len(questions))


# ── report ────────────────────────────────────────────────────────────────────

def write_results(model: str, questions: list[dict], results: dict[str, dict]) -> None:
    lines = [
        "# Benchmark results",
        "",
        f"Model `{model}` (Ollama, temperature 0) · {len(questions)} questions · {date.today()}",
        "",
        "| Condition | Query correct | Answer also stated correctly | Tokens per question | Seconds per question |",
        "|---|---|---|---|---|",
    ]
    for condition in CONDITIONS:
        runs = results[condition].values()
        correct = sum(r["correct"] for r in runs)
        said = sum(r["stated"] for r in runs)
        lines.append(
            f"| {condition} | {correct} / {len(questions)} | {said} / {len(questions)} "
            f"| {sum(r['tokens'] for r in runs) // len(questions)} "
            f"| {sum(r['seconds'] for r in runs) / len(questions):.1f} |"
        )
    lines += ["", "| Id | Question | Needs | schema | ontology |", "|---|---|---|---|---|"]
    for q in questions:
        marks = ["✅" if r["stated"] else "⚠️" if r["correct"] else "❌"
                 for r in (results[c][q["id"]] for c in CONDITIONS)]
        lines.append(f"| {q['id']} | {q['question']} | {q['needs']} | {marks[0]} | {marks[1]} |")
    lines += ["", "✅ correct · ⚠️ right query, wrong sentence · ❌ wrong query",
              "", "The SQL the model wrote for each question is in `results.json`.", ""]

    (HERE / "results.md").write_text("\n".join(lines))
    (HERE / "results.json").write_text(json.dumps({"model": model, "results": results}, indent=2, default=str) + "\n")


# ── entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--model", default=agent.MODEL)
    parser.add_argument("--ids", help="comma-separated question ids; results files are not written")
    args = parser.parse_args()

    questions = json.loads(QUESTIONS.read_text())["questions"]
    if args.ids:
        wanted = set(args.ids.split(","))
        questions = [q for q in questions if q["id"] in wanted]

    agent.check_model(args.model)
    con = connect()
    check_golden(con, questions)
    graph = load_graph()

    results: dict[str, dict] = {}
    for condition in CONDITIONS:
        context_text = render(graph, with_ontology=(condition == "ontology"))
        results[condition] = {}
        for q in questions:
            a = agent.ask(q["question"], con, context_text, model=args.model)
            correct = matches(q["expected"], a.rows)
            results[condition][q["id"]] = {
                "correct": correct, "stated": correct and stated(q["expected"], a.text), "sql": a.sql, "rows": a.rows[:10], "answer": a.text,
                "tokens": a.tokens, "seconds": round(a.seconds, 2), "tool_calls": a.tool_calls,
            }
            log.info("%-8s %s %s  (%.1fs)", condition, q["id"], "correct" if correct else "WRONG", a.seconds)

    for condition in CONDITIONS:
        log.info("%s: %d / %d correct", condition,
                 sum(r["correct"] for r in results[condition].values()), len(questions))
    if not args.ids:
        write_results(args.model, questions, results)
        log.info("Wrote results.md and results.json")


if __name__ == "__main__":
    main()
