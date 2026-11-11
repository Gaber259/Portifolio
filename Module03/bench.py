"""Rebuild, verify and profile the Module 3 fixture without touching a disk DB.

Run from the portfolio root: python Module03/bench.py
Only the named evidence files beside this script are replaced. Stdlib only.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import platform
import re
import sqlite3
from statistics import median
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
INDEXES = {
    "date": "CREATE INDEX ix_orders_ordered_on ON orders(ordered_on)",
    "line_order": "CREATE INDEX ix_orderline_order ON order_line(order_id)",
    "line_product": "CREATE INDEX ix_orderline_product ON order_line(product_id)",
}
INDEX_NAMES = ["ix_orders_ordered_on", "ix_orderline_order", "ix_orderline_product",
               "ix_orders_customer_status"]


def load_queries():
    parts = re.split(r"^-- name: (\w+)\s*$", (HERE / "queries.sql").read_text(encoding="utf-8"), flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def plan(conn, sql):
    return [list(row) for row in conn.execute("EXPLAIN QUERY PLAN " + sql)]


def digest(rows):
    # Some queries intentionally have no ORDER BY; compare result multisets.
    return hashlib.sha256(json.dumps(sorted(rows), ensure_ascii=False).encode("utf-8")).hexdigest()


def measure(conn, sql, samples, batch=1):
    raw_plan = plan(conn, sql)  # Capture plan BEFORE measuring, as required.
    expected = conn.execute(sql).fetchall()  # Warm-up and correctness reference.
    times = []
    for _ in range(samples):
        start = perf_counter_ns()
        for _ in range(batch):
            rows = conn.execute(sql).fetchall()
        times.append((perf_counter_ns() - start) / 1_000_000 / batch)
        assert sorted(rows) == sorted(expected)
    return {"plan": raw_plan, "samples_ms_per_query": times,
            "median_ms": median(times), "batch_size": batch,
            "row_count": len(expected), "result_sha256": digest(expected)}


def reset_indexes(conn):
    for name in INDEX_NAMES:
        conn.execute(f"DROP INDEX IF EXISTS {name}")  # Internal fixed names.


def check_dashboard(rows, expected):
    actual = {city: (customers, int((Decimal(str(revenue)) * 100).quantize(Decimal("1"))))
              for city, customers, revenue in rows}
    assert actual == expected, (actual, expected)
    assert len(rows) == len(actual), "Duplicate city output"
    assert [r[2] for r in rows] == sorted((r[2] for r in rows), reverse=True)
    return actual


def generator_oracle():
    """Independent Python reconstruction: integer cents, no SQL joins/aggregates."""
    cities = {0: "Gütersloh", 1: "Bielefeld", 2: "Paderborn", 3: "Münster"}
    customers, revenue = defaultdict(set), defaultdict(int)
    origin = date(2025, 1, 1)
    for x in range(1, 240001):
        order_id = x % 60000 + 1
        ordered = origin + timedelta(days=order_id % 540)
        if ordered.year != 2025:
            continue
        customer_id = order_id % 2000 + 1
        city = cities[customer_id % 4]
        product_id, qty = x % 500 + 1, 1 + x % 4
        customers[city].add(customer_id)
        revenue[city] += qty * (500 + product_id % 90 * 150)
    return {city: (len(customers[city]), value) for city, value in revenue.items()}


def edge_fixture(queries, schema):
    conn = sqlite3.connect(":memory:", cached_statements=0)
    conn.executescript(schema)
    for table in ("order_line", "orders", "product", "customer"):
        conn.execute(f"DELETE FROM {table}")
    conn.executemany("INSERT INTO customer VALUES(?,?,?)", [
        (1, "Alice", "A"), (2, "Bob", "A"), (3, "No orders", "Absent"),
        (4, "Previous year only", "Old"), (5, "Next year only", "Next"),
        (6, "No lines", "Empty"), (7, "Small price", "B")])
    conn.executemany("INSERT INTO product VALUES(?,?,?)", [(1, "P1", 2.50), (2, "P2", 1.20), (3, "P3", 0.10)])
    conn.executemany("INSERT INTO orders VALUES(?,?,?,?)", [
        (1, 1, "2025-01-01", "late"), (2, 1, "2025-12-31", "late"),
        (3, 2, "2025-06-01", "open"), (4, 4, "2024-12-31", "late"),
        (5, 5, "2026-01-01", "shipped"), (6, 6, "2025-05-01", "open"),
        (7, 7, "2025-07-01", "shipped")])
    conn.executemany("INSERT INTO order_line VALUES(?,?,?)", [
        (1, 1, 2), (1, 2, 2), (2, 1, 1), (2, 1, 1), (3, 1, 3),
        (4, 1, 100), (5, 1, 100), (7, 3, 3)])
    # A: 500+240+250+250+750 = 1990 cents. Repeated lines must survive.
    checked = check_dashboard(conn.execute(queries["dashboard"]).fetchall(),
                              {"A": (2, 1990), "B": (1, 30)})
    late = {name: conn.execute(queries[name]).fetchall()
            for name in ("late_grouped", "late_correlated", "late_window")}
    assert late["late_grouped"] == [(1, "Alice", 2), (4, "Previous year only", 1)]
    assert late["late_grouped"] == late["late_correlated"] == late["late_window"]
    conn.close()
    return {"dashboard_expected_cents": checked, "late_results": late["late_grouped"],
            "checks": ["inclusive 2025 start", "inclusive final day", "exclusive 2026 start",
                       "exclude 2024", "distinct repeated customer", "preserve duplicate lines",
                       "no-order customer absent", "no-line order absent", "decimal cents",
                       "late rewrites exclude zero counts and preserve one row per customer"]}


def render_report(result):
    lines = ["# Module 3 — executed benchmark and verification", "",
             "Generated by `python Module03/bench.py`; all timings below are actual observations.", "",
             f"- UTC run time: {result['environment']['run_utc']}",
             f"- Python: {result['environment']['python']}; SQLite: {result['environment']['sqlite']}",
             f"- Platform: {result['environment']['platform']}",
             "- Fresh in-memory database; one connection, one process, default planner settings, no ANALYZE.",
             "- Statement cache disabled to prevent stale EXPLAIN plans after index changes.",
             f"- One untimed warm-up, {result['environment']['samples']} measured samples per case; fetchall included.",
             "- Single-day cases use 100-query batches; milliseconds below are batch time divided by 100.",
             "- This measures warm in-process queries, not disk cold starts or CLI launch time.", "",
             "## Dataset and verified result", "", f"Row counts: `{result['counts']}`.", "",
             "| City | Distinct purchasing customers | Revenue |", "| --- | ---: | ---: |"]
    lines.extend(f"| {city} | {n} | {revenue:,.2f} |" for city, n, revenue in result["dashboard_rows"])
    lines += ["", "The result agrees with an independent Python reconstruction in integer cents.",
              "The edge fixture also checks year boundaries, repeated customers/lines, absent cities,",
              "orders without lines, decimal values, and equivalence of the late-order rewrites.", "",
              "## Dashboard index experiments", "",
              "Each independent case starts with no secondary indexes. Cumulative cases add indexes in order.", "",
              "| Case | Median ms | Plan differs from baseline? | Same result? |",
              "| --- | ---: | --- | --- |"]
    base = result["dashboard"]["baseline"]
    for name, row in result["dashboard"].items():
        lines.append(f"| {name} | {row['median_ms']:.4f} | {row['plan'] != base['plan']} | {row['result_sha256'] == base['result_sha256']} |")
    lines += ["", "## Controls", "", "| Case | Median ms | Rows | Batch size |", "| --- | ---: | ---: | ---: |"]
    for name, row in result["controls"].items():
        lines.append(f"| {name} | {row['median_ms']:.4f} | {row['row_count']} | {row['batch_size']} |")
    speedup = result["controls"]["single_day_no_index"]["median_ms"] / result["controls"]["single_day_indexed"]["median_ms"]
    lines += ["", f"Observed single-day speedup: **{speedup:.2f}×** in this run.",
              "The date-wrapper query returns the same rows but cannot selectively search the ordinary date index.",
              "The product index helps the product-filter query; that does not make it useful for the dashboard.", "",
              "## Late-order rewrites", "",
              "All three queries return the same 400 customers with 30 late orders each.",
              "A `(customer_id, status)` index is present for the timed comparison; unindexed plans are saved",
              "without timing the large correlated repeated-scan workload. All forms have a customer-ID tie-break.", "",
              "| Query | Median ms | Rows |", "| --- | ---: | ---: |"]
    for name, row in result["late_indexed"].items():
        lines.append(f"| {name} | {row['median_ms']:.4f} | {row['row_count']} |")
    lines += ["", "## Raw evidence", "",
              "- [All sample timings, versions, checks and plans](benchmark-results.json)",
              "- [Raw EXPLAIN QUERY PLAN output](query-plans.txt)",
              "- [Pre-execution predictions](predictions.md)",
              "- [SQL](queries.sql) and [reproduction script](bench.py)", "",
              "No duration is a universal performance claim. Repeat locally and compare the plan before attributing",
              "small timing changes to an index. No repository commit or remote database change is made by this script.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=5)
    args = parser.parse_args()
    if args.samples < 3:
        parser.error("at least three samples are required")
    queries = load_queries()
    schema = (HERE / "setup.sql").read_text(encoding="utf-8")
    assert (HERE / "predictions.md").exists(), "Record predictions before running"
    conn = sqlite3.connect(":memory:", cached_statements=0)
    conn.executescript(schema)
    counts = {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
              for table in ("customer", "product", "orders", "order_line")}
    assert counts == {"customer": 2000, "product": 500, "orders": 60000, "order_line": 240000}
    rows = conn.execute(queries["dashboard"]).fetchall()
    oracle = check_dashboard(rows, generator_oracle())
    result = {"environment": {"run_utc": datetime.now(timezone.utc).isoformat(),
              "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
              "platform": platform.platform(), "samples": args.samples,
              "storage": ":memory:", "cached_statements": 0,
              "automatic_index": conn.execute("PRAGMA automatic_index").fetchone()[0],
              "source_sha256": {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
                                for name in ("setup.sql", "queries.sql", "predictions.md")}},
              "counts": counts, "dashboard_rows": rows, "python_oracle_cents": oracle,
              "edge_fixture": edge_fixture(queries, schema),
              "dashboard": {}, "controls": {}, "late_unindexed_plans": {}, "late_indexed": {}}
    dash = result["dashboard"]
    dash["baseline"] = measure(conn, queries["dashboard"], args.samples)
    for name, ddl in INDEXES.items():
        reset_indexes(conn)
        conn.execute(ddl)
        dash[f"independent_{name}"] = measure(conn, queries["dashboard"], args.samples)
    reset_indexes(conn)
    for name, ddl in INDEXES.items():
        conn.execute(ddl)
        dash[f"cumulative_through_{name}"] = measure(conn, queries["dashboard"], args.samples)
    assert all(v["result_sha256"] == dash["baseline"]["result_sha256"] for v in dash.values())
    controls = result["controls"]
    reset_indexes(conn)
    controls["single_day_no_index"] = measure(conn, queries["single_day"], args.samples, 100)
    controls["product_filter_no_index"] = measure(conn, queries["product_filter"], args.samples)
    conn.execute(INDEXES["date"])
    controls["single_day_indexed"] = measure(conn, queries["single_day"], args.samples, 100)
    controls["wrapped_date_indexed"] = measure(conn, queries["wrapped_date"], args.samples, 100)
    conn.execute(INDEXES["line_product"])
    controls["product_filter_indexed"] = measure(conn, queries["product_filter"], args.samples)
    assert controls["single_day_no_index"]["result_sha256"] == controls["single_day_indexed"]["result_sha256"] == controls["wrapped_date_indexed"]["result_sha256"]
    assert controls["product_filter_no_index"]["result_sha256"] == controls["product_filter_indexed"]["result_sha256"]
    reset_indexes(conn)
    late_names = ("late_grouped", "late_correlated", "late_window")
    result["late_unindexed_plans"] = {name: plan(conn, queries[name]) for name in late_names}
    conn.execute("CREATE INDEX ix_orders_customer_status ON orders(customer_id, status)")
    late_rows = {name: conn.execute(queries[name]).fetchall() for name in late_names}
    expected_late = [(i, f"Customer {i}", 30) for i in range(1, 2001, 5)]
    assert all(value == expected_late for value in late_rows.values())
    result["late_indexed"] = {name: measure(conn, queries[name], args.samples) for name in late_names}
    conn.close()
    raw = []
    for section in ("dashboard", "controls", "late_indexed"):
        for name, entry in result[section].items():
            raw += [f"[{section}/{name}]", "id|parent|notused|detail"]
            raw.extend("|".join(map(str, row)) for row in entry["plan"])
            raw.append("")
    for name, value in result["late_unindexed_plans"].items():
        raw += [f"[late_unindexed/{name}]", "id|parent|notused|detail"]
        raw.extend("|".join(map(str, row)) for row in value)
        raw.append("")
    (HERE / "benchmark-results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (HERE / "query-plans.txt").write_text("\n".join(raw), encoding="utf-8")
    (HERE / "benchmark-results.md").write_text(render_report(result), encoding="utf-8")
    print("PASS: counts, independent cents oracle, edge fixture, all index result comparisons, late rewrites")
    print(f"Evidence: {HERE / 'benchmark-results.md'}")


if __name__ == "__main__":
    main()
