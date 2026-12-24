# Data dictionary: revenue

## Definition

Revenue is the total line price of orders that are processed or delivered. In USD.

## Excludes

- pending, can still be cancelled or modified
- cancelled, because they were refunded

## Example query

```sql
SELECT SUM(oi.price) AS revenue
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
WHERE o.status IN ('processed', 'delivered')
```

## Not the same as

- Net sales, charges minus refunds
- Gross charges, all payments before refunds
