# Benchmark results

Model `qwen2.5` (Ollama, temperature 0) · 20 questions · 2026-12-24

| Condition | Query correct | Answer also stated correctly | Tokens per question | Seconds per question |
|---|---|---|---|---|
| schema | 11 / 20 | 10 / 20 | 2270 | 4.7 |
| ontology | 17 / 20 | 16 / 20 | 3506 | 3.7 |

| Id | Question | Needs | schema | ontology |
|---|---|---|---|---|
| Q01 | How many customers does the store have? | basic | ✅ | ✅ |
| Q02 | How many orders are there in each status? | basic | ✅ | ✅ |
| Q03 | How many products does the store sell? | basic | ✅ | ✅ |
| Q04 | Which customer has placed the most orders, and how many? Give first and last name. | join | ❌ | ❌ |
| Q05 | How many customers have never placed an order? | join | ✅ | ✅ |
| Q06 | How many orders are cancellable? | term: Cancellable order | ❌ | ✅ |
| Q07 | What is the total value of the cancellable orders? | term: Cancellable order; measure: Order value | ❌ | ✅ |
| Q08 | How many orders are exchangeable? | term: Exchangeable order | ❌ | ✅ |
| Q09 | How many shipped orders are there? | term: Shipped order | ❌ | ✅ |
| Q10 | What is the total order value of delivered orders? | measure: Order value | ⚠️ | ⚠️ |
| Q11 | What is the store's net revenue? | measure: Net revenue | ✅ | ✅ |
| Q12 | How much money has been refunded in total? | values | ✅ | ✅ |
| Q13 | How many orders were paid for with PayPal? | join; values | ❌ | ✅ |
| Q14 | What is the total balance left on gift cards? | column meaning | ✅ | ✅ |
| Q15 | How many product variants are out of stock? | term: Unavailable variant | ✅ | ✅ |
| Q16 | Which product has sold the most units in delivered orders? | measure: Units sold; join | ❌ | ✅ |
| Q17 | What is the order value of order #W5838674? | measure: Order value | ❌ | ❌ |
| Q18 | What is the average order value? | measure: Order value | ❌ | ❌ |
| Q19 | Which state has the most orders shipped to it? | column meaning: shipping state | ✅ | ✅ |
| Q20 | How many variants does the T-Shirt product have? | join | ✅ | ✅ |

✅ correct · ⚠️ right query, wrong sentence · ❌ wrong query

The SQL the model wrote for each question is in `results.json`.
