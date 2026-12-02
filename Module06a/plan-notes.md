# Task 4 — explain the reporting plans

The plans use the exact dashboard and monthly SQL from Task 3, including the dashboard cutoff and the corrected SQLite date formatting. Both engines still return the same result hashes: 350 dashboard groups and 1,500 monthly groups, each totalling 21,000,000.00. The database, Parquet file, and Task 3 timing evidence remained unchanged.

## How to read the evidence

Read the DuckDB plan from the scan upward: data enters at the bottom, expressions transform it, aggregation combines it into groups, and the monthly query sorts the groups. `EXPLAIN ANALYZE` executes the query and records actual operator output counts and timings. SQLite's `EXPLAIN QUERY PLAN` describes its chosen access strategy but does not measure operator times. [DuckDB profiling documentation](https://duckdb.org/docs/2.0/guides/meta/explain_analyze) · [SQLite plan documentation](https://www.sqlite.org/eqp.html).

The run used Python 3.14.8, SQLite 3.53.1, and DuckDB 2.0.0 with one thread on 2 December 2026. The readable text and precise JSON profiles come from separate executions; their timings differ. Numbers below are from the JSON profile. They are diagnostic observations, not replacements for Task 3's five-run medians.

Evidence: [DuckDB diagrams](duckdb-plans.txt) · [SQLite access plans](sqlite-plans.txt) · [JSON profiles, checks, SQL, and parameters](plan-results.json) · [Reproduction script](plan.py).

## Dashboard: grouping is the largest measured operator

| Operator, in data-flow order | Output rows | Operator time |
| --- | ---: | ---: |
| TABLE_SCAN / READ_PARQUET | 2,000,000 | 12.717 ms |
| PROJECTION | 2,000,000 | 0.238 ms |
| **HASH_GROUP_BY — largest operator** | **350** | **40.570 ms** |

The scan's `Projections` are `machine_id`, `site`, `technician`, and `part_price`: four of seven columns. All 17 row groups are scanned. The SQL retains `done_on >= '2026-01-01'`, but the physical plan has no remaining filter or date projection. Every input date meets that cutoff; no rows are excluded. This is consistent with the optimizer using the file statistics to remove the redundant condition.

Projection pushdown means the scan requests only the columns needed by the remaining plan. This supports an explanation for less column processing; the projection list alone is not a measurement of physical disk traffic, which also depends on caching and prefetching. [DuckDB Parquet documentation](https://duckdb.org/docs/2.0/data/parquet/overview).

The course suggests that moving rows dominates because grouping produces only 350 rows. Our measured profile gives a different answer: **hash grouping takes more operator time than scanning**. The aggregate still consumes all 2,000,000 input rows, maintaining and updating groups for each one. A small output does not imply little processing.

## Monthly report: the expression projection is the largest operator

| Operator, in data-flow order | Output rows | Operator time |
| --- | ---: | ---: |
| TABLE_SCAN / READ_PARQUET | 2,000,000 | 10.967 ms |
| **PROJECTION — largest operator** | **2,000,000** | **108.969 ms** |
| HASH_GROUP_BY | 1,500 | 47.099 ms |
| ORDER_BY | 1,500 | 0.226 ms |

The scan needs only `done_on`, `machine_id`, and `part_price`. The projection calculates the month with `strftime(done_on, '%Y-%m')` over two million rows before aggregation. This stage dominates the recorded operator timings. It provides evidence that computing the month is an important cost; the profile does not isolate the function from every other operation inside that projection. The final sort handles only 1,500 grouped rows and has a much smaller recorded time.

Both scans output two million rows because the history contains ten copies of the original 200,000 job-part rows, and neither query removes any of them. The monthly COUNT(*) counts job-part rows, not distinct jobs.

## SQLite: full scan and temporary grouping structure

Both queries show:

```text
SCAN report_history
USE TEMP B-TREE FOR GROUP BY
```

There are no indexes on this history table. SQLite visits the table and uses a temporary B-tree for grouping. Its plan does not tell us how much time each step takes, or prove that the temporary structure was written to disk. The monthly plan does not show a separate ORDER BY temporary B-tree.

Together, the plans show different execution strategies: SQLite scans its row-store table and uses a temporary grouping structure; DuckDB projects selected Parquet columns and uses hash aggregation. These differences help explain Task 3's result, but cannot allocate its entire speed difference to a single cause. Storage format, compression, date representation, and engine implementation all differ.

## SELECT * prediction and result

Prediction: selecting every field should increase the scan projections from four to seven, while leaving its output at two million rows.

The executed `EXPLAIN ANALYZE SELECT * FROM read_parquet(?)` confirms all seven projections: `job_id`, `machine_id`, `site`, `technician`, `part_no`, `part_price`, and `done_on`. It scans all 17 row groups and produces 2,000,000 rows. The JSON scan time was 19.936 ms.

This command runs the query inside DuckDB and returns the plan, without transferring two million data rows into Python. Its time therefore does not predict the cost of downloading or rendering the full result in an application. It also removes aggregation, so it is not a controlled comparison of column count alone.

## Points to explain in the pod discussion

- The dashboard's four-column scan demonstrates projection pushdown. The SELECT * experiment shows how the requested columns change.
- A scan's two million output rows and an aggregate's 350 output rows describe different stages; the aggregate still processes the scan's full input.
- Use SQLite's plan to inspect access paths and index choices. Use DuckDB's measured profile to locate expensive operators in an executed report.
- For a manager, show the verified timing comparison, the largest measured operator, and the cost of keeping the analytical copy fresh. A plan alone is not a workload recommendation.

These are technical discussion notes; a live pod discussion is not recorded as completed. Task 5 will test individual inserts and lookups before a final engine recommendation.
