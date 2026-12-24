"""
Check the metric tests with the local agent before spending money on AWS.

Description:
    For each folder, runs its questions twice with the same model: with only the
    table metadata, then with the folder's <metric>-definition.md added. It shows
    whether the questions can tell the two apart. It does not predict how AWS
    Context will score.

Usage:
    python ecommerce/order-management/06-aws-context/local_check.py

Call flow:
    for each folder:
        agent.ask(question, context)                      before
        agent.ask(question, context + <metric>-definition.md)   after
        run_benchmark.matches(golden rows, result rows)
    write local_check_results.md
"""
# ─────────────────────────────────────────────────────
# Author   : Amit Dixit
# GitHub   : https://github.com/inbravo
# Web      : https://inbravo.github.io
# LinkedIn : https://www.linkedin.com/in/inbravo/
# ─────────────────────────────────────────────────────
from __future__ import annotations

import logging
import sys
from datetime import date
from pathlib import Path

HERE    = Path(__file__).resolve().parent
EXAMPLE = HERE.parent

sys.path.insert(0, str(EXAMPLE / "04-agent-query"))
sys.path.insert(0, str(EXAMPLE / "05-benchmark"))
import agent  # noqa: E402
from context import load_graph, render  # noqa: E402
from model import connect  # noqa: E402
from run_benchmark import matches  # noqa: E402
from build_metric_cases import ALL_FOLDER, METRICS, markdown_name, solve  # noqa: E402

log = logging.getLogger("ontology.ecommerce.local_check")


def main() -> None:
    agent.check_model(agent.MODEL)
    con = connect()
    metadata_only = render(load_graph(), with_ontology=False)

    every_case = [case for metric in METRICS for case in metric.cases]
    folders = [(m.folder, m.cases) for m in METRICS] + [(ALL_FOLDER, every_case)]

    summary = ["| Folder | Before | After | Guard after |", "|---|---|---|---|"]
    detail = ["| Folder | Id | Before | After |", "|---|---|---|---|"]
    before_cache: dict[str, bool] = {}    # the 'before' context is the same everywhere

    for folder, cases in folders:
        context_after = metadata_only + "\n\n## Instructions\n" + (HERE / folder / markdown_name(folder)).read_text()
        before_total = after_total = 0
        guards: list[bool] = []

        for case in cases:
            golden = solve(con, case)["rows"]
            if case.id not in before_cache:
                before_cache[case.id] = matches(golden, agent.ask(case.question, con, metadata_only).rows)
            before = before_cache[case.id]
            after = matches(golden, agent.ask(case.question, con, context_after).rows)

            before_total += before
            after_total += after
            if case.guard:
                guards.append(after)
            detail.append(f"| {folder} | {case.id} | {'✅' if before else '❌'} | {'✅' if after else '❌'} |")
            log.info("%-26s %-6s before=%s after=%s", folder, case.id, before, after)

        summary.append(f"| {folder} | {before_total} / {len(cases)} | {after_total} / {len(cases)} "
                       f"| {sum(guards)} / {len(guards)} |")

    report = [
        "# Local check", "",
        f"Model `{agent.MODEL}` (Ollama, temperature 0) · {date.today()}", "",
        "Scores the query result of the local agent. **Not an AWS Context result.**", "",
        *summary, "", *detail, "",
    ]
    (HERE / "local_check_results.md").write_text("\n".join(report))
    print("\n".join(summary))


if __name__ == "__main__":
    main()
