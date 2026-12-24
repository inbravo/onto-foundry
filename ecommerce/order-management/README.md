# E-commerce Order Management

Domain model → ontology → context graph → agent query → benchmark, for an **online store**.

The context graph holds a map of the data: tables, columns, joins and business meaning. It holds **no rows**. The agent reads the map, writes SQL, and the SQL runs on the Parquet files where they are.

```mermaid
flowchart LR
    Q(["Question"]) --> A["Agent<br/>(Ollama)"]
    G[("Context graph<br/>tables · columns · ontology")] --> A
    A -->|writes SQL| D[("Parquet files<br/>via DuckDB views")]
    D -->|rows| A
    A --> R(["Answer"])
```

---

## Files

```
ecommerce/order-management/
├── context.md                   # design decisions and next steps
├── 01-domain-model/
│   ├── model.py                 # one dataclass per table, keys, read-only DuckDB views
│   └── data/                    # nine Parquet files (not in Git)
├── 02-ontology/
│   └── online_store.ttl         # OWL 2 + SKOS + SHACL
├── 03-context-graph/
│   ├── build_graph.py           # adds table metadata to the ontology and checks it
│   ├── metadata_shapes.ttl      # every table and column must be described and linked
│   └── store-context.ttl        # generated
├── 04-agent-query/
│   ├── context.py               # graph → the text the model reads
│   └── agent.py                 # question → SQL → answer
├── 05-benchmark/
│   ├── golden_questions.json    # 20 questions, golden SQL and answers
│   ├── run_benchmark.py         # with and without the ontology
│   ├── results.md               # latest scores
│   └── results.json             # the SQL the model wrote
└── 06-aws-context/              # before/after metric tests for AWS Context
    └── README.md                # how to run them
```

---

## Get the data

The data is the sample store that AWS Context creates, and is not stored in this repo.

1. In the AWS Context console: **Overview → Quick create → Create context with sample data**.
2. In the S3 bucket it creates (`agent-context-sample-…`), open `tables/` and download the Parquet file from each folder.
3. Rename each file to its folder name and place it in `01-domain-model/data/`.
4. Delete the sample Agent Context when you finish, because it is billed while it exists.

| File | Rows |
|---|---|
| `customers.parquet` | 500 |
| `orders.parquet` | 1,000 |
| `order_items.parquet` | 2,978 |
| `products.parquet` | 50 |
| `product_variants.parquet` | 591 |
| `variant_options.parquet` | 1,862 |
| `payment_methods.parquet` | 695 |
| `payments.parquet` | 1,102 |
| `shipments.parquet` | 577 |

---

## Run

Requires Ollama running (`ollama serve`) with `qwen2.5` pulled.

```bash
# From the repo root
make build-ecom   # builds store-context.ttl
make run-ecom     # three demo questions
make bench-ecom   # 20 questions, with and without the ontology (a few minutes)
```

Custom question:

```bash
.venv/bin/python ecommerce/order-management/04-agent-query/agent.py "How many orders are cancellable?"
```

**Read the printed `Result`, not only the sentence.** The first demo question asks for a count and a total together, and `qwen2.5` gets it wrong: it counts order lines (1,277) instead of orders (423), then misquotes the total. Asked separately, as in the benchmark, both are correct (423 and 727,580.50).

---

## Ontology

| Kind | Examples |
|---|---|
| Classes | One per table: `Order`, `Payment`, `ProductVariant`, … |
| Business terms (SHACL rules) | Cancellable order, Exchangeable order, Shipped order, Unavailable variant |
| Measures (SKOS concepts) | Order value, Net revenue, Units sold |
| Allowed values | Order status, transaction type, payment source |

The terms and measures are **this example's own definitions**. Change them to match your business.

---

## Benchmark

`qwen2.5`, temperature 0, one run. Full table in [results.md](05-benchmark/results.md).

| Condition | Query correct | Answer also stated correctly | Tokens per question |
|---|---|---|---|
| Tables and columns only | 11 / 20 | 10 / 20 | 2,270 |
| With the ontology | 17 / 20 | 16 / 20 | 3,506 |

**Query correct** means the agent's last query returned the golden rows. **Stated correctly** means the written answer also quotes them. In both conditions the model ran the right query for delivered order value (626,551.83) and then wrote 62,655.18.

**How to read it**
- The six gains are mostly questions that use a business term or a join the term explains. The golden answers follow the definitions in the ontology, so this measures whether *supplying your definitions* helps. It is not a general accuracy figure.
- The ontology costs about 54% more tokens per question.
- It is one run of one small model on 20 questions.

**The three misses with the ontology**

| Question | What the model did |
|---|---|
| Customer with most orders | Grouped by name, merging five customers called Ava Nguyen into one |
| Value of order `#W5838674` | Dropped the `#` from the order id |
| Average order value | Averaged the line price instead of the order total |

---

## Use the ontology in AWS Context

`online_store.ttl` is one file with no `owl:imports`, so it can be imported: **Ontologies → Import ontology**, then **Agent context → agent-context-sample → Actions → Customize context → Associate ontologies**, then approve the proposed links on the **Curation** tab. This has not been run yet.

---

## Not included

- The sample's documents (store policy, support chats) and glossary terms. Its 25 test questions are in [06-aws-context](06-aws-context/README.md).
- Retrieval: the whole map goes into the prompt. This works for nine tables, not for hundreds.

---

→ [Root README](../../README.md) · [Ontology Basics](../../docs/ontology-basics.md)
