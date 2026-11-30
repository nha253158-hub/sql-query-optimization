-- Schema giong bai truoc (bigdata-database-ingestion-benchmark), ban PostgreSQL
DROP TABLE IF EXISTS order_items, orders, users;

CREATE TABLE users (
    user_id    INTEGER PRIMARY KEY,
    username   VARCHAR(100) NOT NULL,
    email      VARCHAR(150) NOT NULL,
    country    VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE orders (
    order_id     INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(user_id),
    order_date   DATE NOT NULL,
    total_amount NUMERIC(12,2) NOT NULL,
    status       VARCHAR(30) NOT NULL
);
CREATE TABLE order_items (
    item_id      INTEGER PRIMARY KEY,
    order_id     INTEGER NOT NULL REFERENCES orders(order_id),
    product_name VARCHAR(120) NOT NULL,
    quantity     INTEGER NOT NULL,
    unit_price   NUMERIC(10,2) NOT NULL,
    subtotal     NUMERIC(12,2) NOT NULL
);
