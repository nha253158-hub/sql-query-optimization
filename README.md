# Tối ưu truy vấn SQL: WHERE, GROUP BY, HAVING

**Sinh viên:** Nguyễn Thị Thu Hà · **MSSV:** 23001603

Chứng minh hiệu năng được cải thiện khi chỉ viết lại **một mệnh đề**, output không đổi.

Dữ liệu lấy từ bài trước, [bigdata-database-ingestion-benchmark](https://github.com/nha253158-hub/bigdata-database-ingestion-benchmark): `users` (1 triệu dòng), `orders` (1 triệu), `order_items` (2 triệu).

## Kết quả

PostgreSQL: 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1) | median 7 lan chay

| Cap | Menh de | So dong | Output | Cham (ms) | Nhanh (ms) | Nhanh hon |
|---|---|---:|---|---:|---:|---:|
| W1 | WHERE | 26,295 | giong nhau | 726.5 | 5.2 | 140.5x |
| W2 | WHERE | 2,002 | giong nhau | 168.2 | 0.7 | 232.0x |
| G1 | GROUP BY | 1,000,000 | giong nhau | 2,308.1 | 1,597.3 | 1.4x |
| G2 | GROUP BY | 1,000,000 | giong nhau | 2,156.1 | 1,281.8 | 1.7x |
| H1 | HAVING | 666,667 | giong nhau | 1,975.9 | 1,292.0 | 1.5x |
| H2 | HAVING | 35 | giong nhau | 339.2 | 10.0 | 34.0x |


Số liệu phụ thuộc máy chạy; tỉ lệ chênh lệch mới là điều cần quan sát.

## Cách đo
- Mỗi cặp: hai file `.sql` khác nhau đúng một dòng (script tự kiểm tra).
- Output giống nhau: cùng số dòng và `EXCEPT ALL` hai chiều đều rỗng (so tập kết quả, không xét thứ tự vì query không có `ORDER BY`).
- Thời gian: `Execution Time` của `EXPLAIN (ANALYZE, BUFFERS)`, chạy 1 lần làm nóng cache rồi lấy median 7 lần, xen kẽ hai query.
- Hai query dùng chung dữ liệu và index; tắt parallel query và JIT cho cả hai.

## 1. Tối ưu `WHERE`

### W1. Không bọc hàm lên cột có index

Chậm:
```sql
SELECT order_id, user_id, order_date, total_amount
FROM orders
WHERE to_char(order_date, 'YYYY-MM-DD') BETWEEN '2024-03-01' AND '2024-03-07';
```
Nhanh:
```sql
SELECT order_id, user_id, order_date, total_amount
FROM orders
WHERE order_date BETWEEN DATE '2024-03-01' AND DATE '2024-03-07';
```
`to_char(order_date, ...)` buộc `Seq Scan` cả 1 triệu dòng và đổi từng ngày sang chuỗi. So sánh trực tiếp cột với `DATE` thì dùng được `idx_orders_order_date` (`Index Scan`).

Query plan: [chậm](results/w1_slow_plan.txt) · [nhanh](results/w1_fast_plan.txt)

### W2. Không tính toán trên cột có index

Chậm:
```sql
SELECT item_id, order_id, product_name, quantity, subtotal
FROM order_items
WHERE order_id + 0 BETWEEN 500000 AND 501000;
```
Nhanh:
```sql
SELECT item_id, order_id, product_name, quantity, subtotal
FROM order_items
WHERE order_id BETWEEN 500000 AND 501000;
```
`order_id + 0` làm điều kiện không còn *sargable*: quét 2 triệu dòng. Viết `order_id BETWEEN ...` thì chỉ đọc đúng khoảng cần qua `idx_order_items_order_id`.

Query plan: [chậm](results/w2_slow_plan.txt) · [nhanh](results/w2_fast_plan.txt)

## 2. Tối ưu `GROUP BY`

### G1. Gom theo khoá chính thay cho cột chuỗi

Chậm:
```sql
SELECT u.username, u.email, COUNT(*) AS n_orders, SUM(o.total_amount) AS spent
FROM users u JOIN orders o ON o.user_id = u.user_id
GROUP BY u.username, u.email;
```
Nhanh:
```sql
SELECT u.username, u.email, COUNT(*) AS n_orders, SUM(o.total_amount) AS spent
FROM users u JOIN orders o ON o.user_id = u.user_id
GROUP BY u.user_id;
```
Gom theo 2 cột chuỗi phải `HashAggregate` và tràn ra đĩa. Gom theo `u.user_id` cho phép `Merge Join` + `GroupAggregate` trên index. Vẫn `SELECT` được `username`, `email` vì chúng phụ thuộc hàm vào khoá chính.

> Hai query chỉ tương đương khi cặp `(username, email)` là duy nhất. Dữ liệu này thoả mãn (`user_<id>`); nếu có người dùng trùng cả hai thì query thứ nhất sẽ gộp họ lại.

Query plan: [chậm](results/g1_slow_plan.txt) · [nhanh](results/g1_fast_plan.txt)

### G2. Bỏ cột gom thừa

Chậm:
```sql
SELECT order_id, COUNT(*) AS n_items, SUM(subtotal) AS total
FROM order_items
GROUP BY order_id, order_id::text;
```
Nhanh:
```sql
SELECT order_id, COUNT(*) AS n_items, SUM(subtotal) AS total
FROM order_items
GROUP BY order_id;
```
`order_id::text` không tạo thêm nhóm nào nhưng bắt database ép kiểu 2 triệu dòng và sắp xếp thêm (`Incremental Sort`).

Query plan: [chậm](results/g2_slow_plan.txt) · [nhanh](results/g2_fast_plan.txt)

## 3. Tối ưu `HAVING`

### H1. Chọn hàm tổng hợp rẻ hơn

Chậm:
```sql
SELECT order_id, SUM(subtotal) AS total
FROM order_items
GROUP BY order_id
HAVING COUNT(DISTINCT product_name) > 1;
```
Nhanh:
```sql
SELECT order_id, SUM(subtotal) AS total
FROM order_items
GROUP BY order_id
HAVING MIN(product_name) <> MAX(product_name);
```
"Đơn có từ 2 sản phẩm khác nhau": `COUNT(DISTINCT)` phải sắp xếp `product_name` trong từng nhóm. `MIN <> MAX` cho cùng kết quả (cột `NOT NULL`) mà chỉ cần duyệt một lượt.

Query plan: [chậm](results/h1_slow_plan.txt) · [nhanh](results/h1_fast_plan.txt)

### H2. Điều kiện không cần tổng hợp thì đừng đặt trong hàm tổng hợp

Chậm:
```sql
SELECT status, order_date, COUNT(*) AS n_orders, SUM(total_amount) AS revenue
FROM orders
GROUP BY status, order_date
HAVING MIN(order_date) BETWEEN DATE '2024-03-01' AND DATE '2024-03-07';
```
Nhanh:
```sql
SELECT status, order_date, COUNT(*) AS n_orders, SUM(total_amount) AS revenue
FROM orders
GROUP BY status, order_date
HAVING order_date BETWEEN DATE '2024-03-01' AND DATE '2024-03-07';
```
`HAVING MIN(order_date) ...` chỉ lọc được sau khi đã gom cả 1 triệu dòng. `HAVING order_date ...` là điều kiện trên cột gom nhóm, PostgreSQL tự đẩy xuống trước `GROUP BY` và dùng index (xem `Index Cond` trong `h2_fast_plan.txt`). Khi viết tay nên đặt thẳng điều kiện này ở `WHERE`; ở đây giữ trong `HAVING` để hai query chỉ khác nhau mệnh đề `HAVING`.

Query plan: [chậm](results/h2_slow_plan.txt) · [nhanh](results/h2_fast_plan.txt)

## Chạy lại

Cần Python 3, Docker (hoặc PostgreSQL cài sẵn).

```bash
python generate_mock_data.py
docker run -d --name sqlopt -e POSTGRES_PASSWORD=postgres postgres:16
docker cp . sqlopt:/work
docker exec -w /work sqlopt psql -U postgres -f sql/01_schema.sql -f sql/02_load.sql
```

`run_benchmark.py` gọi lệnh `psql` trên máy. Nếu máy có `psql`, mở cổng container (thêm `-p 5433:5432` khi `docker run`), đặt biến môi trường rồi chạy:

```bash
# PowerShell: $env:PGHOST="localhost"; $env:PGPORT="5433"; $env:PGUSER="postgres"; $env:PGPASSWORD="postgres"
export PGHOST=localhost PGPORT=5433 PGUSER=postgres PGPASSWORD=postgres
python run_benchmark.py
```

Nếu không có `psql` trên máy, chạy ngay trong container:

```bash
docker exec sqlopt sh -c "apt-get update && apt-get install -y python3"
docker exec -w /work -e PGUSER=postgres sqlopt python3 run_benchmark.py
docker cp sqlopt:/work/results/. results
```
