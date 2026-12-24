# Top product by revenue

Use the same `scenarios.json` both times.

1. Check that the Agent Context has no retrieval instructions.
2. **Before:** run an evaluation with `scenarios.json`, named `top-product-by-revenue-before`.
3. Paste `top-product-by-revenue-definition.md` into **Actions → Customize context → Customize retrieval instructions** and save.
4. **After:** choose **Duplicate** on that evaluation and name it `top-product-by-revenue-after`.
5. Delete the retrieval instructions.

| Id | Question | Kind | Correct answer | One likely wrong answer |
|---|---|---|---|---|
| TP-1 | What is our top product by revenue, and how much revenue did it bring in? | metric | The top product by revenue is Espresso Machine, with 132,106.91. | The top product by revenue is Espresso Machine, with 278,902.88. |
| TP-2 | What are our top three products by revenue, with the revenue of each? | metric | The top three products by revenue are Espresso Machine (132,106.91), Digital Camera (124,067.07), Laptop (96,954.67). | The top three products by revenue are Espresso Machine (278,902.88), Digital Camera (241,469.98), Laptop (207,890.08). |
| TP-3 | How much revenue did the Espresso Machine bring in? | metric | Espresso Machine revenue is 132,106.91. | Espresso Machine revenue is 278,902.88. |
| TP-G | What is the name of the product that appears on the most order lines across all orders? | guard: must not change | Cycling Helmet appears on the most order lines, 106. | — |

## Golden SQL

**TP-1**

```sql
SELECT p.name, ROUND(SUM(i.price), 2) AS v FROM orders o JOIN order_items i ON i.order_id = o.order_id JOIN products p ON p.product_id = i.product_id WHERE o.status IN ('processed', 'delivered') GROUP BY p.name ORDER BY v DESC LIMIT 1
```

**TP-2**

```sql
SELECT p.name, ROUND(SUM(i.price), 2) AS v FROM orders o JOIN order_items i ON i.order_id = o.order_id JOIN products p ON p.product_id = i.product_id WHERE o.status IN ('processed', 'delivered') GROUP BY p.name ORDER BY v DESC LIMIT 3
```

**TP-3**

```sql
SELECT ROUND(SUM(i.price), 2) FROM orders o JOIN order_items i ON i.order_id = o.order_id JOIN products p ON p.product_id = i.product_id WHERE o.status IN ('processed', 'delivered') AND p.name = 'Espresso Machine'
```

**TP-G**

```sql
SELECT p.name, COUNT(*) AS n FROM orders o JOIN order_items i ON i.order_id = o.order_id JOIN products p ON p.product_id = i.product_id GROUP BY p.name ORDER BY n DESC LIMIT 1
```
