# Store metrics: active customer
- An active customer has at least one order whose status is pending, processed or delivered.
- A customer with only cancelled orders, or with no orders, is not active.
- Customers who are not active are all customers minus active customers.
- Count customers by user_id, never by name.
- Apply a definition above only when the question uses that term. Otherwise include orders of every status.
- Say which definition you used.
