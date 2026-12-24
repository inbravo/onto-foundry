# Store metrics: repeat customer
- A repeat customer has two or more orders with status 'delivered'.
- Pending, processed and cancelled orders do not count towards being a repeat customer.
- Orders from repeat customers means their delivered orders only.
- Count customers by user_id, never by name.
- Apply a definition above only when the question uses that term. Otherwise include orders of every status.
- Say which definition you used.
