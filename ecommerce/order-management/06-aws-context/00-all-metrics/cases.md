# All metrics together

Use the same `scenarios.json` both times.

1. Check that the Agent Context has no retrieval instructions.
2. **Before:** run an evaluation with `scenarios.json`, named `all-metrics-before`.
3. Paste `all-metrics-definition.md` into **Actions → Customize context → Customize retrieval instructions** and save.
4. **After:** choose **Duplicate** on that evaluation and name it `all-metrics-after`.
5. Delete the retrieval instructions.

| Id | Question | Kind | Correct answer | One likely wrong answer |
|---|---|---|---|---|
| REV-1 | What is our total revenue? | metric | Total revenue is 775,152.87. | Total revenue is 1,676,821.06. |
| REV-2 | How much revenue has the Jigsaw Puzzle product brought in? | metric | Jigsaw Puzzle revenue is 2,730.27. | Jigsaw Puzzle revenue is 5,164.77. |
| REV-3 | Which customer has brought in the most revenue, and how much? | metric | Yara Moore brought in the most revenue, 12,157.03. | Fatima Muller brought in the most revenue, 19,977.38. |
| REV-G | What is the total value of pending orders? | guard: must not change | The total value of pending orders is 727,580.50. | — |
| BL-1 | What is our open order backlog? | metric | The open order backlog is 876,181.54. | The open order backlog is 727,580.50. |
| BL-2 | How many orders are in the open order backlog? | metric | There are 525 orders in the open order backlog. | There are 423 orders in the open order backlog. |
| BL-3 | How much of the open order backlog is for the Espresso Machine product? | metric | Espresso Machine accounts for 146,570.87 of the open order backlog. | Espresso Machine accounts for 117,063.84 of the open order backlog. |
| BL-G | How many orders are pending? | guard: must not change | There are 423 pending orders. | — |
| AC-1 | How many active customers do we have? | metric | There are 425 active customers. | There are 438 active customers. |
| AC-2 | How many of our customers are not active? | metric | 75 customers are not active. | 62 customers are not active. |
| AC-3 | How many active customers live in Texas? | metric | 97 active customers live in Texas. | 101 active customers live in Texas. |
| AC-G | How many customers have never placed an order? | guard: must not change | 62 customers have never placed an order. | — |
| RP-1 | How many repeat customers do we have? | metric | There are 81 repeat customers. | There are 305 repeat customers. |
| RP-2 | How many orders came from repeat customers? | metric | Repeat customers account for 172 orders. | Repeat customers account for 867 orders. |
| RP-3 | How many repeat customers live in California? | metric | 11 repeat customers live in California. | 60 repeat customers live in California. |
| RP-G | Which customer has placed the most orders, and how many? | guard: must not change | Harper Johansson has placed the most orders, with 9. | — |
| TP-1 | What is our top product by revenue, and how much revenue did it bring in? | metric | The top product by revenue is Espresso Machine, with 132,106.91. | The top product by revenue is Espresso Machine, with 278,902.88. |
| TP-2 | What are our top three products by revenue, with the revenue of each? | metric | The top three products by revenue are Espresso Machine (132,106.91), Digital Camera (124,067.07), Laptop (96,954.67). | The top three products by revenue are Espresso Machine (278,902.88), Digital Camera (241,469.98), Laptop (207,890.08). |
| TP-3 | How much revenue did the Espresso Machine bring in? | metric | Espresso Machine revenue is 132,106.91. | Espresso Machine revenue is 278,902.88. |
| TP-G | What is the name of the product that appears on the most order lines across all orders? | guard: must not change | Cycling Helmet appears on the most order lines, 106. | — |
| ST-1 | What is our revenue in Texas? | metric | Revenue in Texas is 191,299.23. | Revenue in Texas is 413,660.71. |
| ST-2 | What is our revenue in California? | metric | Revenue in California is 165,748.01. | Revenue in California is 151,897.79. |
| ST-3 | Which three states bring in the most revenue, and how much does each bring in? | metric | The top three states by revenue are TX (191,299.23), CA (165,748.01), CO (57,049.33). | The top three states by revenue are TX (413,660.71), CA (330,188.27), CO (116,237.49). |
| ST-G | How many customers live in Texas? | guard: must not change | 112 customers live in Texas. | — |

## Golden SQL

**REV-1**

```sql
SELECT ROUND(SUM(i.price), 2) FROM orders o JOIN order_items i ON i.order_id = o.order_id WHERE o.status IN ('processed', 'delivered')
```

**REV-2**

```sql
SELECT ROUND(SUM(i.price), 2) FROM orders o JOIN order_items i ON i.order_id = o.order_id JOIN products p ON p.product_id = i.product_id WHERE o.status IN ('processed', 'delivered') AND p.name = 'Jigsaw Puzzle'
```

**REV-3**

```sql
SELECT c.first_name, c.last_name, ROUND(SUM(i.price), 2) AS v FROM orders o JOIN order_items i ON i.order_id = o.order_id JOIN customers c ON c.user_id = o.user_id WHERE o.status IN ('processed', 'delivered') GROUP BY c.user_id, c.first_name, c.last_name ORDER BY v DESC LIMIT 1
```

**REV-G**

```sql
SELECT ROUND(SUM(i.price), 2) FROM orders o JOIN order_items i ON i.order_id = o.order_id WHERE o.status = 'pending'
```

**BL-1**

```sql
SELECT ROUND(SUM(i.price), 2) FROM orders o JOIN order_items i ON i.order_id = o.order_id WHERE o.status IN ('pending', 'processed')
```

**BL-2**

```sql
SELECT COUNT(*) FROM orders o WHERE o.status IN ('pending', 'processed')
```

**BL-3**

```sql
SELECT ROUND(SUM(i.price), 2) FROM orders o JOIN order_items i ON i.order_id = o.order_id JOIN products p ON p.product_id = i.product_id WHERE o.status IN ('pending', 'processed') AND p.name = 'Espresso Machine'
```

**BL-G**

```sql
SELECT COUNT(*) FROM orders WHERE status = 'pending'
```

**AC-1**

```sql
SELECT COUNT(DISTINCT user_id) FROM orders WHERE status <> 'cancelled'
```

**AC-2**

```sql
SELECT COUNT(*) FROM customers WHERE user_id NOT IN (SELECT user_id FROM orders WHERE status <> 'cancelled')
```

**AC-3**

```sql
SELECT COUNT(*) FROM customers WHERE state = 'TX' AND user_id IN (SELECT user_id FROM orders WHERE status <> 'cancelled')
```

**AC-G**

```sql
SELECT COUNT(*) FROM customers WHERE user_id NOT IN (SELECT user_id FROM orders)
```

**RP-1**

```sql
SELECT COUNT(*) FROM (SELECT user_id FROM orders o WHERE o.status = 'delivered' GROUP BY user_id HAVING COUNT(*) >= 2)
```

**RP-2**

```sql
SELECT COUNT(*) FROM orders o WHERE o.status = 'delivered' AND user_id IN (SELECT user_id FROM orders o WHERE o.status = 'delivered' GROUP BY user_id HAVING COUNT(*) >= 2)
```

**RP-3**

```sql
SELECT COUNT(*) FROM customers WHERE state = 'CA' AND user_id IN (SELECT user_id FROM orders o WHERE o.status = 'delivered' GROUP BY user_id HAVING COUNT(*) >= 2)
```

**RP-G**

```sql
SELECT c.first_name, c.last_name, COUNT(*) AS n FROM orders o JOIN customers c ON c.user_id = o.user_id GROUP BY c.user_id, c.first_name, c.last_name ORDER BY n DESC LIMIT 1
```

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

**ST-1**

```sql
SELECT ROUND(SUM(i.price), 2) FROM orders o JOIN order_items i ON i.order_id = o.order_id WHERE o.status IN ('processed', 'delivered') AND o.ship_state = 'TX'
```

**ST-2**

```sql
SELECT ROUND(SUM(i.price), 2) FROM orders o JOIN order_items i ON i.order_id = o.order_id JOIN customers c ON c.user_id = o.user_id WHERE o.status IN ('processed', 'delivered') AND o.ship_state = 'CA'
```

**ST-3**

```sql
SELECT o.ship_state, ROUND(SUM(i.price), 2) AS v FROM orders o JOIN order_items i ON i.order_id = o.order_id WHERE o.status IN ('processed', 'delivered') GROUP BY o.ship_state ORDER BY v DESC LIMIT 3
```

**ST-G**

```sql
SELECT COUNT(*) FROM customers WHERE state = 'TX'
```
