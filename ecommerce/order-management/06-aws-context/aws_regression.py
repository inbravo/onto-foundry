"""
The 25 evaluation questions of the AWS Context sample, used as a regression set.

Description:
    The questions and expected answers are AWS's, copied from the Evaluation tab
    of agent-context-sample. Run them before and after a context change: the
    score should not drop. Questions about tables carry SQL, so their expected
    answers are checked against the Parquet files. Questions about the store
    policy and support chats need documents that are not in this repo.

Usage:
    python ecommerce/order-management/06-aws-context/aws_regression.py
    python ecommerce/order-management/06-aws-context/aws_regression.py --local

Call flow:
    verify(con)        every value returned by the SQL appears in AWS's answer
    write_folder()     07-aws-sample-regression/scenarios.json and cases.md
    local_run(con)     (--local) local agent, without and with all instructions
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
import re
import sys
from datetime import date
from pathlib import Path

HERE    = Path(__file__).resolve().parent
EXAMPLE = HERE.parent

sys.path.insert(0, str(EXAMPLE / "01-domain-model"))
from model import connect  # noqa: E402

log = logging.getLogger("ontology.ecommerce.aws_regression")

FOLDER = HERE / "07-aws-sample-regression"

ITEMS    = "FROM orders o JOIN order_items i ON i.order_id = o.order_id"
PRODUCTS = f"{ITEMS} JOIN products p ON p.product_id = i.product_id"
MOVED    = """
FROM orders o JOIN customers c ON c.user_id = o.user_id
WHERE (o.ship_address1, o.ship_address2, o.ship_city, o.ship_state, o.ship_zip)
      IS DISTINCT FROM (c.address1, c.address2, c.city, c.state, c.zip)
"""

# (question, AWS's expected answer, SQL or None when the answer is in documents)
QUESTIONS: tuple[tuple[str, str, str | None], ...] = (
    ("How many different products does the store sell?",
     "The store sells 50 products.",
     "SELECT COUNT(*) FROM products"),
    ("How many T-Shirt variants are available to buy right now?",
     "10 T-Shirt variants are available.",
     "SELECT COUNT(*) FROM product_variants v JOIN products p ON p.product_id = v.product_id "
     "WHERE p.name = 'T-Shirt' AND v.available"),
    ("How many orders are still pending, and what are they worth in total?",
     "423 orders are pending, worth $727,580.50 in total.",
     f"SELECT COUNT(DISTINCT o.order_id), ROUND(SUM(i.price), 2) {ITEMS} WHERE o.status = 'pending'"),
    ("How many orders are there in each status?",
     "Orders by status: pending 423, delivered 373, cancelled 102, processed 102.",
     "SELECT status, COUNT(*) FROM orders GROUP BY status"),
    ("How many refunds has the store issued, and how much did they total?",
     "The store issued 102 refunds totalling $174,087.69.",
     "SELECT COUNT(*), ROUND(SUM(amount), 2) FROM payments WHERE transaction_type = 'refund'"),
    ("Which product brought in the most revenue from delivered orders?",
     "Digital Camera, with $106,557.95 from delivered orders.",
     f"SELECT p.name, ROUND(SUM(i.price), 2) AS v {PRODUCTS} WHERE o.status = 'delivered' "
     "GROUP BY p.name ORDER BY v DESC LIMIT 1"),
    ("Which customer has placed the most orders?",
     "Harper Johansson, with 9 orders.",
     "SELECT c.first_name, c.last_name, COUNT(*) AS n FROM orders o JOIN customers c ON c.user_id = o.user_id "
     "GROUP BY c.user_id, c.first_name, c.last_name ORDER BY n DESC LIMIT 1"),
    ("How many customers have never placed an order?",
     "62 customers have never placed an order.",
     "SELECT COUNT(*) FROM customers WHERE user_id NOT IN (SELECT user_id FROM orders)"),
    ("How many saved payment methods of each kind do customers have?",
     "Saved payment methods: 239 credit cards, 234 gift cards, 222 PayPal accounts.",
     "SELECT source, COUNT(*) FROM payment_methods GROUP BY source"),
    ("How many customers have had an order shipped somewhere other than their home address, and how many orders was that?",
     "163 customers, across 200 orders.",
     f"SELECT COUNT(DISTINCT o.user_id), COUNT(*) {MOVED}"),
    ("Which state do the most customers live in?",
     "TX, with 112 customers.",
     "SELECT state, COUNT(*) AS n FROM customers GROUP BY state ORDER BY n DESC LIMIT 1"),
    ("Which product has the single most expensive variant, and what does it cost?",
     "Espresso Machine, at $3,289.46.",
     "SELECT p.name, v.price FROM product_variants v JOIN products p ON p.product_id = v.product_id "
     "ORDER BY v.price DESC LIMIT 1"),
    ("What is the combined balance of all customers' gift cards?",
     "$12,348.00 across 234 gift cards.",
     "SELECT ROUND(SUM(gift_card_balance), 2), COUNT(*) FROM payment_methods WHERE source = 'gift_card'"),
    ("How many orders include at least one laptop?",
     "79 orders include a laptop.",
     f"SELECT COUNT(DISTINCT o.order_id) {PRODUCTS} WHERE p.name = 'Laptop'"),
    ("Can a customer cancel an order that has already been processed?",
     "No. Only orders that are still pending can be cancelled.", None),
    ("How long does a refund take to arrive?",
     "Refunds to a gift card are immediate; refunds to other payment methods take 5 to 7 business days.", None),
    ("What reasons can a customer give for cancelling an order?",
     "Either 'no longer needed' or 'ordered by mistake'.", None),
    ("Can a customer exchange a delivered shirt for a pair of shoes?",
     "No. An item can only be exchanged for another variant of the same product.", None),
    ("How does support confirm who a customer is?",
     "By finding their account from their email, or from their name and ZIP code.", None),
    ("Where can the refund for a returned item go?",
     "To the original payment method or to an existing gift card.", None),
    ("What did Ivan Hernandez ask customer support to do about order #W5838674?",
     "Ivan Hernandez asked to exchange the Espresso Machine (pressure: 15 bar to 9 bar) and the Laptop "
     "(processor: i5 to i7; ram: 16GB to 32GB; storage: 512GB SSD to 1TB SSD).", None),
    ("What did Fatima Wilson ask customer support to do about order #W5272531?",
     "Fatima Wilson asked to return the Electric Kettle, Electric Toothbrush (x2), and Hiking Boots, "
     "with the refund going to their credit card.", None),
    ("What did Emma Smith ask customer support to do about order #W2417020?",
     "Emma Smith asked to cancel the order, giving the reason 'no longer needed'.", None),
    ("What did Aarav Anderson ask customer support to do about order #W9300146?",
     "Aarav Anderson asked to change the Desk Lamp (brightness: low to medium; power source: USB to AC adapter).", None),
    ("How much did Ivan Hernandez pay for the delivered order they asked to exchange items from?",
     "$6,070.19, for order #W5838674.",
     "SELECT ROUND(SUM(price), 2) FROM order_items WHERE order_id = '#W5838674'"),
)


# ── checks ────────────────────────────────────────────────────────────────────

def missing_values(con, sql: str, expected: str) -> list:
    """Values the SQL returns that AWS's expected answer does not mention."""
    numbers = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", expected)]
    text = expected.lower()
    missing = []
    for row in con.execute(sql).fetchall():
        for value in row:
            if isinstance(value, str):
                if value.replace("_", " ").lower() not in text:
                    missing.append(value)
            elif not any(abs(value - n) <= 0.01 for n in numbers):
                missing.append(value)
    return missing


def verify(con) -> int:
    failures = 0
    for question, expected, sql in QUESTIONS:
        missing = missing_values(con, sql, expected) if sql else []
        if missing:
            failures += 1
            log.warning("Data disagrees with AWS's answer: %s -> %s", question, missing)
    checked = sum(1 for _, _, sql in QUESTIONS if sql)
    log.info("AWS expected answers: %d of %d table questions agree with the data", checked - failures, checked)
    return failures


def write_folder() -> None:
    FOLDER.mkdir(exist_ok=True)
    scenarios = [{"scenarioId": f"AWS-{n:02d}", "query": q,
                  "groundTruth": {"expectedResponse": {"text": e}}}
                 for n, (q, e, _) in enumerate(QUESTIONS, 1)]
    (FOLDER / "scenarios.json").write_text(json.dumps({"scenarios": scenarios}, indent=2) + "\n")

    lines = [
        "# AWS sample regression", "",
        "The 25 questions on the Evaluation tab of `agent-context-sample`. Questions and answers are AWS's.", "",
        "Run them before and after a context change, with the same metrics. The score should not drop.", "",
        "| Id | Question | Expected answer | Answered from |", "|---|---|---|---|",
    ]
    for n, (q, e, sql) in enumerate(QUESTIONS, 1):
        lines.append(f"| AWS-{n:02d} | {q} | {e} | {'tables' if sql else 'documents'} |")
    (FOLDER / "cases.md").write_text("\n".join(lines) + "\n")


# ── local agent ───────────────────────────────────────────────────────────────

def local_run(con) -> None:
    """Run the table questions with the local agent, without and with all instructions."""
    sys.path.insert(0, str(EXAMPLE / "04-agent-query"))
    sys.path.insert(0, str(EXAMPLE / "05-benchmark"))
    import agent
    from build_metric_cases import ALL_FOLDER, markdown_name
    from context import load_graph, render
    from run_benchmark import matches

    agent.check_model(agent.MODEL)
    before_context = render(load_graph(), with_ontology=False)
    after_context = (before_context + "\n\n## Instructions\n"
                     + (HERE / ALL_FOLDER / markdown_name(ALL_FOLDER)).read_text())

    rows, totals = [], [0, 0]
    for n, (question, _, sql) in enumerate(QUESTIONS, 1):
        if not sql:
            continue
        golden = [list(r) for r in con.execute(sql).fetchall()]
        marks = [matches(golden, agent.ask(question, con, c).rows) for c in (before_context, after_context)]
        totals = [t + m for t, m in zip(totals, marks)]
        rows.append(f"| AWS-{n:02d} | {question} | " + " | ".join("✅" if m else "❌" for m in marks) + " |")
        log.info("AWS-%02d before=%s after=%s", n, *marks)

    report = [
        "# Local regression check", "",
        f"Model `{agent.MODEL}` (Ollama, temperature 0) · {date.today()} · table questions only", "",
        "**Not an AWS Context result.**", "",
        f"Before: {totals[0]} / {len(rows)} · With all instructions: {totals[1]} / {len(rows)}", "",
        "| Id | Question | Before | After |", "|---|---|---|---|", *rows, "",
    ]
    (FOLDER / "local_check_results.md").write_text("\n".join(report))
    print(report[6])


# ── entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    con = connect()
    failures = verify(con)
    write_folder()
    log.info("Wrote %s (%d scenarios)", FOLDER.name, len(QUESTIONS))
    if "--local" in sys.argv:
        local_run(con)
    sys.exit(1 if failures else 0)
