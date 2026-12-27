# Metric tests on the AWS Context sample

Shows whether adding business definitions to `agent-context-sample` improves its answers, without breaking answers it already gets right.

For the story in one page, with the before and after AWS traces, open [context-readiness-story.html](context-readiness-story.html) in a browser.

| Folder | Questions | Purpose |
|---|---|---|
| `00-all-metrics` | 24 | All definitions together |
| `01-revenue` … `06-revenue-by-state` | 4 each | One definition alone |
| `07-aws-sample-regression` | 25 | AWS's own evaluation questions |

Each metric folder holds:

| File | Use |
|---|---|
| `<metric>-definition.md`, for example `revenue-definition.md` | Paste into the retrieval instructions |
| `scenarios.json` | Evaluation questions, the same before and after |
| `cases.md` | Steps, correct answer, one likely wrong answer, golden SQL |

Folders 01–06 each have three metric questions and one guard question that must not change. Folder 07 has `scenarios.json` and `cases.md` only.

## Run it: four evaluations

```mermaid
flowchart LR
    A["No instructions"] --> B["Before<br/>00 and 07"]
    B --> C["Paste<br/>all-metrics-definition.md"]
    C --> D["After<br/>Duplicate both runs"]
    D --> E{"00 up?<br/>07 not down?"}
    E -->|yes| F["Keep"]
    E -->|no| G["Test folders 01–06<br/>one at a time"]
```

1. Confirm that the Agent Context has no retrieval instructions.
2. Evaluate `00-all-metrics/scenarios.json` and `07-aws-sample-regression/scenarios.json`. Choose Correctness, Goal success rate and retrieval latency.
3. Open **Actions → Customize context → Customize retrieval instructions**, paste `00-all-metrics/all-metrics-definition.md`, and save. It can take a few minutes to apply.
4. Choose **Duplicate** on both evaluations and run them again.
5. Record the scores in `results_sheet.md`, then delete the instructions.

The single **before** run of `00-all-metrics` also gives the before score for every metric folder, because nothing had been added. Run folders 01–06 to show one definition on its own, or to find the rule that caused a drop.

- Upload format: the fields follow the `StartEvaluation` API. If the console rejects a file, compare it with **View examples** on the Evaluation tab.
- Each run is billed, and so is the sample while it exists.
- Scores can vary between runs. Repeat a run before reading much into a one-question change.

## Why retrieval instructions

| Way to add a definition | Can be removed | Good for |
|---|---|---|
| **Retrieval instructions** | Yes, delete them | Business definitions, as here |
| Data dictionary upload | No simple undo found | Column meanings and units |
| Query examples upload | No simple undo found | Trusted SQL for hard joins |
| Ontology association | Review in Curation | Shared business concepts |

Retrieval instructions are one set per Agent Context, up to 2,048 characters. They apply to agentic retrieval, which is what evaluations use.

## Local check

`qwen2.5` with table metadata only, then with the folder's `.md` file added. One run, temperature 0. **Not an AWS Context result.**

| Questions | Before | After |
|---|---|---|
| 24 metric questions | 8 | 20 |
| 15 of AWS's 25 (those answered from tables) | 8 | 10 |

- **Revenue** counts processed and delivered orders, as `revenue-definition.md` says.
- **Scoping.** Every definition file except `revenue-definition.md` says to apply a definition only when the question uses its term. The revenue guard question passed without it.
- **Each definition on its own** answers all four of its questions, 24 of 24.
- **Combined, they interfere.** Three repeat-customer questions and one top-product question still fail in the combined file.
- **Repeat customer carries a trusted query** for the number of their orders, because wording alone kept counting customers. That question shows the query is picked up, not that the model worked it out. The query is not in the combined file.
- One AWS question (orders shipped somewhere other than the home address) was right before and wrong after.

Details: [local_check_results.md](local_check_results.md) and [07 results](07-aws-sample-regression/local_check_results.md).

## Limits of this test

- AWS's 25 questions mostly state their definition ("revenue from delivered orders"), so expect them to hold steady, not rise. They are the regression set.
- The definitions and the metric questions were written together. Before claiming an improvement, add a few questions written by someone else.
- The definitions were tuned until their own four questions passed, so test them with questions they have not seen.
- The definitions are choices for this demo. A real business must confirm its own.

## Files

| Script | What it does |
|---|---|
| `build_metric_cases.py` | Computes every expected answer from the Parquet files and writes folders 00–06 |
| `aws_regression.py` | Writes folder 07 and checks AWS's table answers against the data |
| `local_check.py` | Runs the metric questions with the local Ollama agent, before and after |

```bash
python ecommerce/order-management/06-aws-context/build_metric_cases.py
```

```bash
python ecommerce/order-management/06-aws-context/aws_regression.py --local
```
