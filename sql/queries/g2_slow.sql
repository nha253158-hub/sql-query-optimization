SELECT order_id, COUNT(*) AS n_items, SUM(subtotal) AS total
FROM order_items
GROUP BY order_id, order_id::text
