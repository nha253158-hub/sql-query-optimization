SELECT order_id, SUM(subtotal) AS total
FROM order_items
GROUP BY order_id
HAVING MIN(product_name) <> MAX(product_name)
