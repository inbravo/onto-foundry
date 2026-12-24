# Revenue by state

Use the same `scenarios.json` both times.

1. Check that the Agent Context has no retrieval instructions.
2. **Before:** run an evaluation with `scenarios.json`, named `revenue-by-state-before`.
3. Paste `revenue-by-state-definition.md` into **Actions → Customize context → Customize retrieval instructions** and save.
4. **After:** choose **Duplicate** on that evaluation and name it `revenue-by-state-after`.
5. Delete the retrieval instructions.

| Id | Question | Kind | Correct answer | One likely wrong answer |
|---|---|---|---|---|
| ST-1 | What is our revenue in Texas? | metric | Revenue in Texas is 191,299.23. | Revenue in Texas is 413,660.71. |
| ST-2 | What is our revenue in California? | metric | Revenue in California is 165,748.01. | Revenue in California is 151,897.79. |
| ST-3 | Which three states bring in the most revenue, and how much does each bring in? | metric | The top three states by revenue are TX (191,299.23), CA (165,748.01), CO (57,049.33). | The top three states by revenue are TX (413,660.71), CA (330,188.27), CO (116,237.49). |
| ST-G | How many customers live in Texas? | guard: must not change | 112 customers live in Texas. | — |

## Golden SQL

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
