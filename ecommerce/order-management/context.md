# E-commerce Order Management — Context

## Domain

An online store: customers, orders, products and variants, payments and shipments.

## Benchmark question

> How many orders are cancellable, and what are they worth in total?

## Entities

| Entity | Table | Key |
|--------|-------|-----|
| `Customer` | `customers` | `user_id` |
| `Order` | `orders` | `order_id` |
| `OrderItem` | `order_items` | `order_id`, `line_number` |
| `Product` | `products` | `product_id` |
| `ProductVariant` | `product_variants` | `item_id` |
| `VariantOption` | `variant_options` | `item_id`, `option_name` |
| `PaymentMethod` | `payment_methods` | `payment_method_id` |
| `Payment` | `payments` | `order_id`, `payment_number` |
| `Shipment` | `shipments` | `tracking_id`, `order_id` |

## Design decisions

**Metadata in the graph, rows at the source.** Unlike the insurance examples, which load records as triples and query with SPARQL, this graph holds only the map. The agent writes SQL. This is how a context layer such as AWS Context works.

**Statuses are plain text.** Rules use `"pending"`, not a named individual, so the same ontology matches the values in the columns.

**No answers in the prompt.** The prompt is generated from the graph. It has no example queries, so the benchmark measures what the context provides.

**Read-only SQL.** The agent runs a single SELECT. DuckDB can reach only `01-domain-model/data/`, and that setting is locked.

**Data is not committed.** The files hold names, emails and addresses. They appear to be benchmark data, and AWS's terms for republishing them are not known.

## Observations from the data

- Price paid equals the current variant price on every line in this sample.
- Cancelled and processed orders also have tracking numbers.
- Several customers share a name, so group by `user_id`.

## Wave 2 upgrade paths

- Add the store policy documents and answer questions that need both rules and rows
- Retrieve only the relevant part of the graph for each question
- Count distinct orders after joining order lines, and format large numbers in code rather than in the model
- State the order id format and the customer key in the ontology, then re-run the benchmark
- Run the same golden questions against AWS Context and compare

## Stack

- `duckdb` — read-only views over Parquet
- `rdflib` — ontology and context graph
- `pyshacl` — checks on the graph (optional)
- `ollama` — local model (`qwen2.5`)
