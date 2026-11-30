SELECT order_id, user_id, order_date, total_amount
FROM orders
WHERE order_date BETWEEN DATE '2024-03-01' AND DATE '2024-03-07'
