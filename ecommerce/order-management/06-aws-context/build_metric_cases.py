"""
Source of truth for the metric tests on the AWS Context sample.

Description:
    Each metric has Markdown to paste into the Agent Context's retrieval
    instructions and questions to run before and after. Expected answers and
    one likely wrong answer are computed from the Parquet files, so no number
    is typed by hand. Running this writes one folder per metric.

Usage:
    python ecommerce/order-management/06-aws-context/build_metric_cases.py

Call flow:
    build(con)
      -> solve(con, case)      run the golden SQL and the likely-wrong SQL
      -> write_folder()        <metric>-definition.md, scenarios.json, cases.md
    write_results_sheet()      only if it does not exist yet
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
from dataclasses import dataclass
from pathlib import Path

HERE    = Path(__file__).resolve().parent
EXAMPLE = HERE.parent

sys.path.insert(0, str(EXAMPLE / "01-domain-model"))
from model import connect  # noqa: E402  (also sets up logging)

log = logging.getLogger("ontology.ecommerce.metric_cases")

INSTRUCTIONS_LIMIT = 2048     # AWS Context limit for retrieval instructions
ALL_FOLDER = "00-all-metrics"
# Without this, a model may apply a definition to questions that never use the term.
SCOPE_RULE = ("Apply a definition above only when the question uses that term. "
              "Otherwise include orders of every status.")


@dataclass(frozen=True)
class Case:
    id: str
    question: str
    sql: str                  # golden
    answer: str               # sentence with {0}, {1} … or {rows}
    wrong: str = ""           # SQL for one likely wrong reading
    guard: bool = False       # must be right before and after


@dataclass(frozen=True)
class Metric:
    folder: str
    title: str
    rules: tuple[str, ...]    # the Markdown bullets
    cases: tuple[Case, ...]
    document: str = ""        # full Markdown, used instead of the bullets in this folder
    trusted: str = ""         # trusted SQL and notes, added after the bullets in this folder only


# ── SQL fragments ─────────────────────────────────────────────────────────────

ITEMS     = "FROM orders o JOIN order_items i ON i.order_id = o.order_id"
PRODUCTS  = f"{ITEMS} JOIN products p ON p.product_id = i.product_id"
BUYERS    = f"{ITEMS} JOIN customers c ON c.user_id = o.user_id"
MONEY     = "ROUND(SUM(i.price), 2)"
DELIVERED = "o.status = 'delivered'"
OPEN      = "o.status IN ('pending', 'processed')"
REVENUE   = "o.status IN ('processed', 'delivered')"


def repeat_ids(where: str) -> str:
    return f"SELECT user_id FROM orders o WHERE {where} GROUP BY user_id HAVING COUNT(*) >= 2"


# ── metrics ───────────────────────────────────────────────────────────────────

REPEAT_TRUSTED = """
## Trusted query: orders from repeat customers

```sql
SELECT COUNT(*) FROM orders WHERE status = 'delivered' AND user_id IN
  (SELECT user_id FROM orders WHERE status = 'delivered' GROUP BY user_id HAVING COUNT(*) >= 2)
```

For any other question that names a customer, join customers and return first_name and last_name.
"""

REVENUE_RULE = ("Revenue is the total line price (sum of order_items.price) of orders that are "
                "processed or delivered, in USD.")

REVENUE_DOCUMENT = """# Data dictionary: revenue

## Definition

Revenue is the total line price of orders that are processed or delivered. In USD.

## Excludes

- pending, can still be cancelled or modified
- cancelled, because they were refunded

## Example query

```sql
SELECT SUM(oi.price) AS revenue
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
WHERE o.status IN ('processed', 'delivered')
```

## Per customer

Group by user_id, then show first_name and last_name. Two customers can share a name.

## Not the same as

- Net sales, charges minus refunds
- Gross charges, all payments before refunds
"""

METRICS: tuple[Metric, ...] = (
    Metric("01-revenue", "Revenue", (
        REVENUE_RULE,
        "Revenue excludes pending orders, which can still be cancelled or modified, and cancelled orders, which were refunded.",
        "Revenue is not net sales (charges minus refunds) or gross charges (all payments before refunds).",
        "Order value is not revenue: it is the sum of order_items.price for the orders asked about, whatever their status.",
    ), (
        Case("REV-1", "What is our total revenue?",
             f"SELECT {MONEY} {ITEMS} WHERE {REVENUE}",
             "Total revenue is {0}.",
             f"SELECT {MONEY} {ITEMS}"),
        Case("REV-2", "How much revenue has the Jigsaw Puzzle product brought in?",
             f"SELECT {MONEY} {PRODUCTS} WHERE {REVENUE} AND p.name = 'Jigsaw Puzzle'",
             "Jigsaw Puzzle revenue is {0}.",
             f"SELECT {MONEY} {PRODUCTS} WHERE p.name = 'Jigsaw Puzzle'"),
        Case("REV-3", "Which customer has brought in the most revenue, and how much?",
             f"SELECT c.first_name, c.last_name, {MONEY} AS v {BUYERS} WHERE {REVENUE} "
             "GROUP BY c.user_id, c.first_name, c.last_name ORDER BY v DESC LIMIT 1",
             "{0} {1} brought in the most revenue, {2}.",
             f"SELECT c.first_name, c.last_name, {MONEY} AS v {BUYERS} "
             "GROUP BY c.user_id, c.first_name, c.last_name ORDER BY v DESC LIMIT 1"),
        Case("REV-G", "What is the total value of pending orders?",
             f"SELECT {MONEY} {ITEMS} WHERE o.status = 'pending'",
             "The total value of pending orders is {0}.", guard=True),
    ), document=REVENUE_DOCUMENT),
    Metric("02-open-order-backlog", "Open order backlog", (
        "Open orders are orders whose status is 'pending' or 'processed'. Delivered and cancelled orders are not open.",
        "Open order backlog is the value of open orders: the sum of their order_items.price.",
        "The number of orders in the backlog is the number of distinct open orders.",
        "Pending orders alone are not the backlog.",
    ), (
        Case("BL-1", "What is our open order backlog?",
             f"SELECT {MONEY} {ITEMS} WHERE {OPEN}",
             "The open order backlog is {0}.",
             f"SELECT {MONEY} {ITEMS} WHERE o.status = 'pending'"),
        Case("BL-2", "How many orders are in the open order backlog?",
             f"SELECT COUNT(*) FROM orders o WHERE {OPEN}",
             "There are {0} orders in the open order backlog.",
             "SELECT COUNT(*) FROM orders WHERE status = 'pending'"),
        Case("BL-3", "How much of the open order backlog is for the Espresso Machine product?",
             f"SELECT {MONEY} {PRODUCTS} WHERE {OPEN} AND p.name = 'Espresso Machine'",
             "Espresso Machine accounts for {0} of the open order backlog.",
             f"SELECT {MONEY} {PRODUCTS} WHERE o.status = 'pending' AND p.name = 'Espresso Machine'"),
        Case("BL-G", "How many orders are pending?",
             "SELECT COUNT(*) FROM orders WHERE status = 'pending'",
             "There are {0} pending orders.", guard=True),
    )),
    Metric("03-active-customer", "Active customer", (
        "An active customer has at least one order whose status is pending, processed or delivered.",
        "A customer with only cancelled orders, or with no orders, is not active.",
        "Customers who are not active are all customers minus active customers.",
        "Count customers by user_id, never by name.",
    ), (
        Case("AC-1", "How many active customers do we have?",
             "SELECT COUNT(DISTINCT user_id) FROM orders WHERE status <> 'cancelled'",
             "There are {0} active customers.",
             "SELECT COUNT(DISTINCT user_id) FROM orders"),
        Case("AC-2", "How many of our customers are not active?",
             "SELECT COUNT(*) FROM customers WHERE user_id NOT IN (SELECT user_id FROM orders WHERE status <> 'cancelled')",
             "{0} customers are not active.",
             "SELECT COUNT(*) FROM customers WHERE user_id NOT IN (SELECT user_id FROM orders)"),
        Case("AC-3", "How many active customers live in Texas?",
             "SELECT COUNT(*) FROM customers WHERE state = 'TX' AND user_id IN (SELECT user_id FROM orders WHERE status <> 'cancelled')",
             "{0} active customers live in Texas.",
             "SELECT COUNT(*) FROM customers WHERE state = 'TX' AND user_id IN (SELECT user_id FROM orders)"),
        Case("AC-G", "How many customers have never placed an order?",
             "SELECT COUNT(*) FROM customers WHERE user_id NOT IN (SELECT user_id FROM orders)",
             "{0} customers have never placed an order.", guard=True),
    )),
    Metric("04-repeat-customer", "Repeat customer", (
        "Order count means every order, including cancelled and pending ones.",
        "A repeat customer is a person with two or more orders with status 'delivered'.",
        "Group customers by user_id and show them by first_name and last_name.",
    ), (
        Case("RP-1", "How many repeat customers do we have?",
             f"SELECT COUNT(*) FROM ({repeat_ids(DELIVERED)})",
             "There are {0} repeat customers.",
             f"SELECT COUNT(*) FROM ({repeat_ids('true')})"),
        Case("RP-2", "How many orders came from repeat customers?",
             f"SELECT COUNT(*) FROM orders o WHERE {DELIVERED} AND user_id IN ({repeat_ids(DELIVERED)})",
             "Repeat customers account for {0} orders.",
             f"SELECT COUNT(*) FROM orders o WHERE user_id IN ({repeat_ids('true')})"),
        Case("RP-3", "How many repeat customers live in California?",
             f"SELECT COUNT(*) FROM customers WHERE state = 'CA' AND user_id IN ({repeat_ids(DELIVERED)})",
             "{0} repeat customers live in California.",
             f"SELECT COUNT(*) FROM customers WHERE state = 'CA' AND user_id IN ({repeat_ids('true')})"),
        Case("RP-G", "Which customer has placed the most orders, and how many?",
             "SELECT c.first_name, c.last_name, COUNT(*) AS n FROM orders o JOIN customers c ON c.user_id = o.user_id "
             "GROUP BY c.user_id, c.first_name, c.last_name ORDER BY n DESC LIMIT 1",
             "{0} {1} has placed the most orders, with {2}.", guard=True),
    ), trusted=REPEAT_TRUSTED),
    Metric("05-top-product-by-revenue", "Top product by revenue", (
        REVENUE_RULE,
        "The top product by revenue has the highest revenue, not the most units or the most orders.",
        "A product includes all its variants: group by order_items.product_id and show products.name.",
        "order_items.line_number is a line's position in its order, not a quantity. Count order lines with COUNT(*).",
    ), (
        Case("TP-1", "What is our top product by revenue, and how much revenue did it bring in?",
             f"SELECT p.name, {MONEY} AS v {PRODUCTS} WHERE {REVENUE} GROUP BY p.name ORDER BY v DESC LIMIT 1",
             "The top product by revenue is {0}, with {1}.",
             f"SELECT p.name, {MONEY} AS v {PRODUCTS} GROUP BY p.name ORDER BY v DESC LIMIT 1"),
        Case("TP-2", "What are our top three products by revenue, with the revenue of each?",
             f"SELECT p.name, {MONEY} AS v {PRODUCTS} WHERE {REVENUE} GROUP BY p.name ORDER BY v DESC LIMIT 3",
             "The top three products by revenue are {rows}.",
             f"SELECT p.name, {MONEY} AS v {PRODUCTS} GROUP BY p.name ORDER BY v DESC LIMIT 3"),
        Case("TP-3", "How much revenue did the Espresso Machine bring in?",
             f"SELECT {MONEY} {PRODUCTS} WHERE {REVENUE} AND p.name = 'Espresso Machine'",
             "Espresso Machine revenue is {0}.",
             f"SELECT {MONEY} {PRODUCTS} WHERE p.name = 'Espresso Machine'"),
        Case("TP-G", "What is the name of the product that appears on the most order lines across all orders?",
             f"SELECT p.name, COUNT(*) AS n {PRODUCTS} GROUP BY p.name ORDER BY n DESC LIMIT 1",
             "{0} appears on the most order lines, {1}.", guard=True),
    )),
    Metric("06-revenue-by-state", "Revenue by state", (
        REVENUE_RULE,
        "For revenue or sales by state, use the state the order was shipped to: orders.ship_state.",
        "customers.state is where the customer lives. Use it only for questions about where customers live.",
    ), (
        Case("ST-1", "What is our revenue in Texas?",
             f"SELECT {MONEY} {ITEMS} WHERE {REVENUE} AND o.ship_state = 'TX'",
             "Revenue in Texas is {0}.",
             f"SELECT {MONEY} {ITEMS} WHERE o.ship_state = 'TX'"),
        Case("ST-2", "What is our revenue in California?",
             f"SELECT {MONEY} {BUYERS} WHERE {REVENUE} AND o.ship_state = 'CA'",
             "Revenue in California is {0}.",
             f"SELECT {MONEY} {BUYERS} WHERE {REVENUE} AND c.state = 'CA'"),
        Case("ST-3", "Which three states bring in the most revenue, and how much does each bring in?",
             f"SELECT o.ship_state, {MONEY} AS v {ITEMS} WHERE {REVENUE} GROUP BY o.ship_state ORDER BY v DESC LIMIT 3",
             "The top three states by revenue are {rows}.",
             f"SELECT o.ship_state, {MONEY} AS v {ITEMS} GROUP BY o.ship_state ORDER BY v DESC LIMIT 3"),
        Case("ST-G", "How many customers live in Texas?",
             "SELECT COUNT(*) FROM customers WHERE state = 'TX'",
             "{0} customers live in Texas.", guard=True),
    )),
)


# ── solving ───────────────────────────────────────────────────────────────────

def show(value) -> str:
    if isinstance(value, float):
        return f"{value:,.2f}"
    return f"{value:,}" if isinstance(value, int) else str(value)


def sentence(template: str, rows: list[tuple]) -> str:
    if "{rows}" in template:
        return template.format(rows=", ".join(f"{r[0]} ({show(r[1])})" for r in rows))
    return template.format(*[show(v) for v in rows[0]])


def solve(con, case: Case) -> dict:
    """
    Compute a case's answers from the data.

    Args:
        con: connection from model.connect()
        case: the test case
    Returns:
        dict: golden rows, expected sentence and the likely wrong sentence
    Raises:
        ValueError: the wrong reading gives the same answer, so the case tests nothing
    """
    rows = con.execute(case.sql).fetchall()
    solved = {"rows": [list(r) for r in rows], "expected": sentence(case.answer, rows), "wrong": ""}
    if case.wrong:
        solved["wrong"] = sentence(case.answer, con.execute(case.wrong).fetchall())
        if solved["wrong"] == solved["expected"]:
            raise ValueError(f"{case.id}: the likely wrong reading gives the same answer")
    return solved


def assertions(solved: dict) -> list[str]:
    values = [v for row in solved["rows"] for v in row]
    return [f"The answer states {show(v)}." for v in values]


# ── writing ───────────────────────────────────────────────────────────────────

def markdown_name(folder: str) -> str:
    """File name of a folder's instructions, unique across folders: 01-revenue -> revenue-definition.md."""
    return f"{folder.split('-', 1)[1]}-definition.md"


def instructions(title: str, rules: tuple[str, ...]) -> str:
    """Markdown built from a metric's bullets."""
    text = "\n".join([f"# Store metrics: {title.lower()}", *(f"- {r}" for r in rules),
                      f"- {SCOPE_RULE}",
                      "- Say which definition you used."]) + "\n"
    return checked(title, text)


def checked(title: str, text: str) -> str:
    """Refuse text that AWS Context would reject as retrieval instructions."""
    if len(text) > INSTRUCTIONS_LIMIT:
        raise ValueError(f"{title}: {len(text)} characters is over the {INSTRUCTIONS_LIMIT} limit")
    if re.search(r"[\[{][A-Z][A-Z0-9_]*[\]}]|</?\s*\w+\s*>", text):
        raise ValueError(f"{title}: contains a placeholder or tag that AWS Context rejects")
    return text


def write_folder(folder: str, title: str, text: str, solved: list[tuple[Case, dict]]) -> None:
    path = HERE / folder
    path.mkdir(exist_ok=True)
    name = markdown_name(folder)
    (path / name).write_text(text)

    scenarios = [{
        "scenarioId": case.id,
        "query": case.question,
        "groundTruth": {
            "expectedResponse": {"text": s["expected"]},
            "assertions": [{"text": a} for a in assertions(s)],
        },
    } for case, s in solved]
    (path / "scenarios.json").write_text(json.dumps({"scenarios": scenarios}, indent=2) + "\n")

    lines = [
        f"# {title}", "",
        "Use the same `scenarios.json` both times.", "",
        "1. Check that the Agent Context has no retrieval instructions.",
        f"2. **Before:** run an evaluation with `scenarios.json`, named `{folder[3:]}-before`.",
        f"3. Paste `{name}` into **Actions → Customize context → Customize retrieval instructions** and save.",
        f"4. **After:** choose **Duplicate** on that evaluation and name it `{folder[3:]}-after`.",
        "5. Delete the retrieval instructions.", "",
        "| Id | Question | Kind | Correct answer | One likely wrong answer |",
        "|---|---|---|---|---|",
    ]
    for case, s in solved:
        kind = "guard: must not change" if case.guard else "metric"
        lines.append(f"| {case.id} | {case.question} | {kind} | {s['expected']} | {s['wrong'] or '—'} |")
    lines += ["", "## Golden SQL", ""]
    for case, _ in solved:
        lines += [f"**{case.id}**", "", "```sql", case.sql, "```", ""]
    (path / "cases.md").write_text("\n".join(lines))


def write_results_sheet() -> None:
    """A blank sheet for AWS scores. Never overwritten, so recorded runs are safe."""
    path = HERE / "results_sheet.md"
    if path.exists():
        return
    lines = ["# AWS evaluation results", "",
             "| Folder | Run | Correctness | Goal success | Latency (ms) | Notes |",
             "|---|---|---|---|---|---|"]
    for folder in [ALL_FOLDER, *(m.folder for m in METRICS), "07-aws-sample-regression"]:
        lines += [f"| {folder} | {run} |  |  |  |  |" for run in ("before", "after")]
    path.write_text("\n".join(lines) + "\n")


def build(con) -> None:
    everything: list[tuple[Case, dict]] = []
    for metric in METRICS:
        solved = [(case, solve(con, case)) for case in metric.cases]
        write_folder(metric.folder, metric.title, checked(metric.title, metric.document) if metric.document
                     else checked(metric.title, instructions(metric.title, metric.rules) + metric.trusted), solved)
        everything += solved
        log.info("%-26s %d cases", metric.folder, len(solved))

    rules = tuple(dict.fromkeys(rule for metric in METRICS for rule in metric.rules))
    combined = instructions("All", rules)
    write_folder(ALL_FOLDER, "All metrics together", combined, everything)
    log.info("%-26s %d cases, instructions %d of %d characters",
             ALL_FOLDER, len(everything), len(combined), INSTRUCTIONS_LIMIT)
    write_results_sheet()


# ── entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    build(connect())
