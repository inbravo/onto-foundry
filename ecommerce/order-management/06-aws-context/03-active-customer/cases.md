# Active customer

Use the same `scenarios.json` both times.

1. Check that the Agent Context has no retrieval instructions.
2. **Before:** run an evaluation with `scenarios.json`, named `active-customer-before`.
3. Paste `active-customer-definition.md` into **Actions → Customize context → Customize retrieval instructions** and save.
4. **After:** choose **Duplicate** on that evaluation and name it `active-customer-after`.
5. Delete the retrieval instructions.

| Id | Question | Kind | Correct answer | One likely wrong answer |
|---|---|---|---|---|
| AC-1 | How many active customers do we have? | metric | There are 425 active customers. | There are 438 active customers. |
| AC-2 | How many of our customers are not active? | metric | 75 customers are not active. | 62 customers are not active. |
| AC-3 | How many active customers live in Texas? | metric | 97 active customers live in Texas. | 101 active customers live in Texas. |
| AC-G | How many customers have never placed an order? | guard: must not change | 62 customers have never placed an order. | — |

## Golden SQL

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
