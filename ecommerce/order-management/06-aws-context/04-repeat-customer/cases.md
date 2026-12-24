# Repeat customer

Use the same `scenarios.json` both times.

1. Check that the Agent Context has no retrieval instructions.
2. **Before:** run an evaluation with `scenarios.json`, named `repeat-customer-before`.
3. Paste `repeat-customer-definition.md` into **Actions → Customize context → Customize retrieval instructions** and save.
4. **After:** choose **Duplicate** on that evaluation and name it `repeat-customer-after`.
5. Delete the retrieval instructions.

| Id | Question | Kind | Correct answer | One likely wrong answer |
|---|---|---|---|---|
| RP-1 | How many repeat customers do we have? | metric | There are 81 repeat customers. | There are 305 repeat customers. |
| RP-2 | How many orders came from repeat customers? | metric | Repeat customers account for 172 orders. | Repeat customers account for 867 orders. |
| RP-3 | How many repeat customers live in California? | metric | 11 repeat customers live in California. | 60 repeat customers live in California. |
| RP-G | Which customer has placed the most orders, and how many? | guard: must not change | Harper Johansson has placed the most orders, with 9. | — |

## Golden SQL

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
