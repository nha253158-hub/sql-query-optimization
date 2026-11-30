SELECT order_id, user_id, order_date, total_amount
FROM orders
WHERE to_char(order_date, 'YYYY-MM-DD') BETWEEN '2024-03-01' AND '2024-03-07'
