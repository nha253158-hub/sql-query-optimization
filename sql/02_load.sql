-- Chay bang psql tu thu muc goc cua repo
\copy users       FROM 'data/users_1m.csv'       WITH (FORMAT csv, HEADER true)
\copy orders      FROM 'data/orders_1m.csv'      WITH (FORMAT csv, HEADER true)
\copy order_items FROM 'data/order_items_2m.csv' WITH (FORMAT csv, HEADER true)

CREATE INDEX idx_orders_order_date    ON orders(order_date);
CREATE INDEX idx_orders_user_id       ON orders(user_id);
CREATE INDEX idx_order_items_order_id ON order_items(order_id);
VACUUM ANALYZE;
