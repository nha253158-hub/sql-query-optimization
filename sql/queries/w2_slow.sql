SELECT item_id, order_id, product_name, quantity, subtotal
FROM order_items
WHERE order_id + 0 BETWEEN 500000 AND 501000
