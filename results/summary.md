PostgreSQL: 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1) | median 7 lan chay

| Cap | Menh de | So dong | Output | Cham (ms) | Nhanh (ms) | Nhanh hon |
|---|---|---:|---|---:|---:|---:|
| W1 | WHERE | 26,295 | giong nhau | 726.5 | 5.2 | 140.5x |
| W2 | WHERE | 2,002 | giong nhau | 168.2 | 0.7 | 232.0x |
| G1 | GROUP BY | 1,000,000 | giong nhau | 2,308.1 | 1,597.3 | 1.4x |
| G2 | GROUP BY | 1,000,000 | giong nhau | 2,156.1 | 1,281.8 | 1.7x |
| H1 | HAVING | 666,667 | giong nhau | 1,975.9 | 1,292.0 | 1.5x |
| H2 | HAVING | 35 | giong nhau | 339.2 | 10.0 | 34.0x |
