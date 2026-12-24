# Store metrics: open order backlog
- Open orders are orders whose status is 'pending' or 'processed'. Delivered and cancelled orders are not open.
- Open order backlog is the value of open orders: the sum of their order_items.price.
- The number of orders in the backlog is the number of distinct open orders.
- Pending orders alone are not the backlog.
- Apply a definition above only when the question uses that term. Otherwise include orders of every status.
- Say which definition you used.
