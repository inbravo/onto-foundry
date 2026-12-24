"""
E-commerce agent: question -> SQL -> answer, guided by the context graph.

Description:
    The model reads a description of the tables taken from the context graph,
    writes one SELECT statement through the run_sql tool, and answers from the
    result. The graph guides the SQL; the SQL runs on the Parquet files.

Usage:
    python ecommerce/order-management/04-agent-query/agent.py
    python ecommerce/order-management/04-agent-query/agent.py "How many orders are cancellable?"

Call flow:
    ask(question, con, context)
      -> ollama.chat with the run_sql tool
      -> run_sql(con, sql)   one SELECT only, on the DuckDB views
      -> loop until the model answers or MAX_ITER is reached
"""
# ─────────────────────────────────────────────────────
# Author   : Amit Dixit
# GitHub   : https://github.com/inbravo
# Web      : https://inbravo.github.io
# LinkedIn : https://www.linkedin.com/in/inbravo/
# ─────────────────────────────────────────────────────
from __future__ import annotations

import json
import logging
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

EXAMPLE = Path(__file__).resolve().parents[1]
ROOT    = EXAMPLE.parents[1]

sys.path.insert(0, str(ROOT / "_shared"))
sys.path.insert(0, str(EXAMPLE / "01-domain-model"))
sys.path.insert(0, str(EXAMPLE / "04-agent-query"))
import logging_config  # noqa: E402

logging_config.setup()
log = logging.getLogger("ontology.ecommerce.agent")
logging.getLogger("httpx").setLevel(logging.WARNING)

import duckdb  # noqa: E402
import ollama  # noqa: E402
from context import load_graph, render  # noqa: E402
from model import connect  # noqa: E402

MODEL    = os.environ.get("OLLAMA_MODEL", "qwen2.5")
MAX_ITER = 6
MAX_ROWS = 50                 # rows shown back to the model
OPTIONS  = {"temperature": 0, "seed": 7, "num_ctx": 16384}

SYSTEM = """You are a data analyst for an online store.
Answer the question by writing DuckDB SQL and running it with the run_sql tool.

Rules:
1. Always call run_sql before answering. Never guess a number.
2. Use only the tables and columns listed below.
3. Make the last query return exactly the answer to the question, and nothing more.
4. If a query fails, fix it and run it again.
5. Then answer in one or two sentences.

"""

TOOLS = [{
    "type": "function",
    "function": {
        "name": "run_sql",
        "description": "Run one read-only SELECT statement on the store database and return the rows.",
        "parameters": {
            "type": "object",
            "properties": {"sql": {"type": "string", "description": "A single DuckDB SELECT statement."}},
            "required": ["sql"],
        },
    },
}]


@dataclass
class Answer:
    text: str = ""
    sql: str = ""                                    # last statement that ran
    rows: list = field(default_factory=list)         # its result
    tool_calls: int = 0
    tokens: int = 0
    seconds: float = 0.0


# ── SQL tool ──────────────────────────────────────────────────────────────────

def run_sql(con: duckdb.DuckDBPyConnection, sql: str) -> list[tuple]:
    """
    Run one SELECT statement.

    Args:
        con: connection from model.connect()
        sql: the statement written by the model
    Returns:
        list[tuple]: result rows
    Raises:
        ValueError: not exactly one SELECT statement
        duckdb.Error: the statement failed
    """
    statements = con.extract_statements(sql)
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Only one SELECT statement is allowed.")
    return con.execute(statements[0]).fetchall()


# ── agent loop ────────────────────────────────────────────────────────────────

def ask(question: str, con: duckdb.DuckDBPyConnection, context_text: str, model: str = MODEL) -> Answer:
    """
    Run the tool-call loop for one question.

    Args:
        question: the question in plain English
        con: connection from model.connect()
        context_text: table description from context.render()
        model: Ollama model name
    Returns:
        Answer: text, last SQL and rows, and what it cost
    """
    answer = Answer()
    started = time.perf_counter()
    messages = [
        {"role": "system", "content": SYSTEM + context_text},
        {"role": "user",   "content": question},
    ]

    for _ in range(MAX_ITER):
        response = ollama.chat(model=model, messages=messages, tools=TOOLS, options=OPTIONS)
        answer.tokens += (response.prompt_eval_count or 0) + (response.eval_count or 0)
        msg = response.message
        messages.append({"role": "assistant", "content": msg.content or "", "tool_calls": msg.tool_calls})

        if not msg.tool_calls:
            answer.text = (msg.content or "").strip()
            break

        for call in msg.tool_calls:
            answer.tool_calls += 1
            sql = str(call.function.arguments.get("sql", ""))
            try:
                rows = run_sql(con, sql)
                answer.sql, answer.rows = sql, [list(r) for r in rows]
                result = json.dumps(rows[:MAX_ROWS], default=str)
            except Exception as exc:  # the model reads the error and retries
                result = json.dumps({"error": str(exc)})
            log.debug("SQL: %s -> %s", sql, result[:300])
            messages.append({"role": "tool", "content": result})
    else:
        answer.text = "Stopped: too many tool calls without a final answer."

    answer.seconds = time.perf_counter() - started
    return answer


def check_model(model: str) -> None:
    available = [m.model for m in ollama.list().models]
    if not any(m == model or m.startswith(model + ":") for m in available):
        log.error("Model '%s' is not installed. Available: %s", model, available)
        log.error("Run:  ollama pull %s", model)
        sys.exit(1)


# ── entry point ───────────────────────────────────────────────────────────────

DEMO_QUESTIONS = [
    "How many orders are cancellable, and what are they worth in total?",
    "Which customer has placed the most orders?",
    "What is the store's net revenue?",
]

if __name__ == "__main__":
    check_model(MODEL)
    con = connect()
    context_text = render(load_graph(), with_ontology=True)

    for question in sys.argv[1:] or DEMO_QUESTIONS:
        result = ask(question, con, context_text)
        print(f"\n{'─' * 70}\nQ: {question}\n{'─' * 70}")
        print(f"SQL: {result.sql}")
        print(f"Result: {result.rows[:MAX_ROWS]}")   # trust this over the sentence
        print(f"A: {result.text}")
        print(f"({result.tool_calls} queries, {result.tokens} tokens, {result.seconds:.1f}s)")
