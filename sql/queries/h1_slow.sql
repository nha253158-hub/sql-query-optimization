SELECT order_id, SUM(subtotal) AS total
FROM order_items
GROUP BY order_id
HAVING COUNT(DISTINCT product_name) > 1
