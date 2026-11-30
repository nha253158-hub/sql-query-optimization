"""Chay tung cap query: kiem tra output giong nhau, do Execution Time, luu query plan.

Dung: python run_benchmark.py  (ket noi qua bien moi truong PGHOST, PGUSER, PGPASSWORD, PGDATABASE)
Chi can lenh psql, khong can thu vien ngoai.
"""
import difflib
import json
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).parent
PAIRS = {"w1": "WHERE", "w2": "WHERE", "g1": "GROUP BY", "g2": "GROUP BY",
         "h1": "HAVING", "h2": "HAVING"}
RUNS = 7
# Tat parallel va JIT de so lieu on dinh, ap dung nhu nhau cho ca hai query
SETUP = "SET max_parallel_workers_per_gather = 0; SET jit = off; "


def psql(sql):
    cmd = ["psql", "-X", "-q", "-At", "-v", "ON_ERROR_STOP=1", "-c", SETUP + sql]
    return subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8").stdout


def read(name):
    return (ROOT / "sql" / "queries" / f"{name}.sql").read_text(encoding="utf-8").strip()


def explain(query, fmt):
    return psql(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT {fmt}) {query}")


def main():
    results = ROOT / "results"
    results.mkdir(exist_ok=True)
    lines = [f"PostgreSQL: {psql('SHOW server_version').strip()} | median {RUNS} lan chay", "",
             "| Cap | Menh de | So dong | Output | Cham (ms) | Nhanh (ms) | Nhanh hon |",
             "|---|---|---:|---|---:|---:|---:|"]
    for pair, clause in PAIRS.items():
        slow, fast = read(f"{pair}_slow"), read(f"{pair}_fast")

        # 1. Hai query chi duoc khac nhau o dung mot dong (menh de dang xet)
        diff = [d for d in difflib.ndiff(slow.splitlines(), fast.splitlines()) if d[0] in "+-"]
        assert len(diff) == 2 and all(d[2:].startswith(clause) for d in diff), (pair, diff)

        # 2. Output giong nhau: EXCEPT ALL hai chieu deu rong
        n_slow, n_fast, only_slow, only_fast = map(int, psql(
            f"WITH a AS ({slow}), b AS ({fast}) SELECT (SELECT count(*) FROM a), (SELECT count(*) FROM b), "
            "(SELECT count(*) FROM (TABLE a EXCEPT ALL TABLE b) x), "
            "(SELECT count(*) FROM (TABLE b EXCEPT ALL TABLE a) y)").strip().split("|"))
        assert n_slow == n_fast > 0 and only_slow == only_fast == 0, f"{pair}: output khac nhau"

        # 3. Do thoi gian: 1 lan lam nong cache, sau do chay xen ke
        times = {"slow": [], "fast": []}
        for i in range(RUNS + 1):
            for kind, q in (("slow", slow), ("fast", fast)):
                t = json.loads(explain(q, "JSON"))[0]["Execution Time"]
                if i:
                    times[kind].append(t)
        s, f = (statistics.median(times[k]) for k in ("slow", "fast"))
        lines.append(f"| {pair.upper()} | {clause} | {n_slow:,} | giong nhau | {s:,.1f} | {f:,.1f} | {s / f:.1f}x |")
        print(lines[-1], flush=True)

        for kind, q in (("slow", slow), ("fast", fast)):
            (results / f"{pair}_{kind}_plan.txt").write_text(
                f"{q};\n\n{explain(q, 'TEXT')}", encoding="utf-8")

    (results / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
