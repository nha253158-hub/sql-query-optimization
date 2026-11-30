SELECT u.username, u.email, COUNT(*) AS n_orders, SUM(o.total_amount) AS spent
FROM users u JOIN orders o ON o.user_id = u.user_id
GROUP BY u.username, u.email
