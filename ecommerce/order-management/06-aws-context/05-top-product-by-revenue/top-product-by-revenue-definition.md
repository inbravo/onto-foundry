# Store metrics: top product by revenue
- Revenue is the total line price (sum of order_items.price) of orders that are processed or delivered, in USD.
- The top product by revenue has the highest revenue, not the most units or the most orders.
- A product includes all its variants: group by order_items.product_id and show products.name.
- order_items.line_number is a line's position in its order, not a quantity. Count order lines with COUNT(*).
- Apply a definition above only when the question uses that term. Otherwise include orders of every status.
- Say which definition you used.
