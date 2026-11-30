SELECT status, order_date, COUNT(*) AS n_orders, SUM(total_amount) AS revenue
FROM orders
GROUP BY status, order_date
HAVING MIN(order_date) BETWEEN DATE '2024-03-01' AND DATE '2024-03-07'
