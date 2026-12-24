# Open order backlog

Use the same `scenarios.json` both times.

1. Check that the Agent Context has no retrieval instructions.
2. **Before:** run an evaluation with `scenarios.json`, named `open-order-backlog-before`.
3. Paste `open-order-backlog-definition.md` into **Actions → Customize context → Customize retrieval instructions** and save.
4. **After:** choose **Duplicate** on that evaluation and name it `open-order-backlog-after`.
5. Delete the retrieval instructions.

| Id | Question | Kind | Correct answer | One likely wrong answer |
|---|---|---|---|---|
| BL-1 | What is our open order backlog? | metric | The open order backlog is 876,181.54. | The open order backlog is 727,580.50. |
| BL-2 | How many orders are in the open order backlog? | metric | There are 525 orders in the open order backlog. | There are 423 orders in the open order backlog. |
| BL-3 | How much of the open order backlog is for the Espresso Machine product? | metric | Espresso Machine accounts for 146,570.87 of the open order backlog. | Espresso Machine accounts for 117,063.84 of the open order backlog. |
| BL-G | How many orders are pending? | guard: must not change | There are 423 pending orders. | — |

## Golden SQL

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
