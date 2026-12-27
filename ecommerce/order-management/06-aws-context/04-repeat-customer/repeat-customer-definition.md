# Store metrics: repeat customer
- Order count means every order, including cancelled and pending ones.
- A repeat customer is a person with two or more orders with status 'delivered'.
- Group customers by user_id and show them by first_name and last_name.
- Apply a definition above only when the question uses that term. Otherwise include orders of every status.
- Say which definition you used.

## Trusted query: orders from repeat customers

```sql
SELECT COUNT(*) FROM orders WHERE status = 'delivered' AND user_id IN
  (SELECT user_id FROM orders WHERE status = 'delivered' GROUP BY user_id HAVING COUNT(*) >= 2)
```

For any other question that names a customer, join customers and return first_name and last_name.
