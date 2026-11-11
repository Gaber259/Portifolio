# Module 5 — measured trade-offs

Run (UTC): 2026-11-11T20:38:26.275668+00:00. Python 3.14.8; SQLite 3.53.1.
Platform: Windows-11-10.0.26300-SP0

Fresh on-disk SQLite database; one connection; no ANALYZE. Statement cache disabled.
Each read pair receives one untimed warm-up per query, then five alternating timed runs.
Times include execute and fetching all result rows; correctness checks are outside the timer.
The two pairs have separate normalized measurements to limit comparison-order effects.
These are warm local measurements, not the production story’s 40-second query.

## Data and correctness

Counts: `{'flat_jobpart': 200000, 'machine': 50, 'part': 10, 'job': 20000, 'job_part': 200000, 'report_jobpart': 200000}`.
Every base query matches the independent Python oracle: **350 rows, total 722,610.00**.
The cutoff is 2026-03-01 inclusive. This fixture ends on 2026-03-31; it is not a rolling 90-day query.

## Dashboard reads

| Paired experiment | Design | Median ms | All five samples (ms) |
| --- | --- | ---: | --- |
| indexed | normalized | 87.801 | 90.464, 87.801, 97.252, 86.297, 85.139 |
| indexed | report | 105.161 | 106.188, 105.161, 106.260, 104.562, 103.253 |
| no_index | normalized | 106.052 | 99.593, 106.499, 99.510, 106.052, 106.716 |
| no_index | report | 78.793 | 78.793, 79.383, 78.522, 74.640, 113.519 |

## One site change — writes

Each sample starts with Gütersloh, sets Bielefeld, and commits; restoration is outside the timer.
The report’s machine index is present here. Input, row counts, and final values are verified.

| Table | Rows changed per sample | Median ms, including commit | Five samples (ms) |
| --- | ---: | ---: | --- |
| machine | 1 | 5.234 | 16.306, 5.234, 5.252, 4.960, 5.002 |
| report_jobpart | 4,000 | 34.736 | 34.736, 40.217, 35.294, 33.988, 33.926 |

## Storage

`dbstat` allocated B-tree pages; 1 KiB = 1,024 bytes. Indexes are shown separately.

| Design | Table KiB | Index KiB | Table + index KiB |
| --- | ---: | ---: | ---: |
| 3NF tables | 3976.0 | 4000.0 | 7976.0 |
| Report with index | 10832.0 | 2920.0 | 13752.0 |
| Report without index | 10832.0 | 0.0 | 10832.0 |

The report's refresh metadata adds 4.0 KiB.
The original flat staging table, other designs, schema pages, and free pages are excluded from each design total.
Whole-file size cannot be attributed to one design because all designs coexist in this experiment.
Dropping an index frees pages for reuse; it does not necessarily shrink the database file.

## Full report refresh

Without the report index, rebuilding 200,000 rows and committing took a median **274.634 ms** across five runs.
The metadata timestamp and row count update in the same transaction. This recurring work belongs in the design decision.

## Optional six-table comparison

Both wide queries return 3,500 groups and total 722,610.00. The wide report has no secondary index.
Both narrow and wide no-index report cases are available, so dropping an index is not confused with adding dimensions.
The wider experiment also changes grouping grain and row width; it is not a pure isolation of join count.

| Design | Median ms | Rows |
| --- | ---: | ---: |
| six_table | 139.186 | 3500 |
| wide_report | 125.815 | 3500 |

## Optional DuckDB comparison

DuckDB 2.0.0, 1 thread; same source rows loaded through typed CSV interchange.
Import and CSV export are outside the read timer. No DuckDB secondary indexes are created.
Five alternating runs follow an untimed warm-up for each design; all rows match the same Python oracle.

| Design | Median ms | Rows |
| --- | ---: | ---: |
| normalized | 11.847 | 350 |
| report | 6.100 | 350 |

## Reproduction and raw evidence

- [Benchmark script](bench.py) and [SQL](queries.sql).
- [All timings, plans, object sizes, settings, and result hashes](benchmark-results.json).
- [SQLite plans](query-plans.txt) and [DuckDB plans](duckdb-plans.txt).
