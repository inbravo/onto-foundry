# Revenue

Use the same `scenarios.json` both times.

1. Check that the Agent Context has no retrieval instructions.
2. **Before:** run an evaluation with `scenarios.json`, named `revenue-before`.
3. Paste `revenue-definition.md` into **Actions → Customize context → Customize retrieval instructions** and save.
4. **After:** choose **Duplicate** on that evaluation and name it `revenue-after`.
5. Delete the retrieval instructions.

| Id | Question | Kind | Correct answer | One likely wrong answer |
|---|---|---|---|---|
| REV-1 | What is our total revenue? | metric | Total revenue is 775,152.87. | Total revenue is 1,676,821.06. |
| REV-2 | How much revenue has the Jigsaw Puzzle product brought in? | metric | Jigsaw Puzzle revenue is 2,730.27. | Jigsaw Puzzle revenue is 5,164.77. |
| REV-3 | Which customer has brought in the most revenue, and how much? | metric | Yara Moore brought in the most revenue, 12,157.03. | Fatima Muller brought in the most revenue, 19,977.38. |
| REV-G | What is the total value of pending orders? | guard: must not change | The total value of pending orders is 727,580.50. | — |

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
