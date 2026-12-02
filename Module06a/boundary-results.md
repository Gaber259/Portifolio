# Task 5 — point writes and lookups

Fresh in-memory tables; prebuilt identical rows. One discarded warm-up per condition, five runs alternating engine order. Insert timing includes BEGIN/commit where used; lookup timing includes execute/fetchone and building the result list. Content and missing-key checks are outside timings. No disk durability measured.

| Mode | Engine | Insert median ms | Lookup median ms | Insert range ms | Lookup range ms |
| --- | --- | ---: | ---: | --- | --- |
| course_loop | sqlite | 1.348 | 1.685 | 1.200–1.396 | 1.662–1.847 |
| course_loop | duckdb | 673.972 | 512.613 | 619.795–729.600 | 481.450–543.323 |
| transaction_loop | sqlite | 1.385 | 1.845 | 1.296–1.529 | 1.784–1.952 |
| transaction_loop | duckdb | 492.975 | 479.192 | 450.261–520.784 | 459.787–558.735 |
| transaction_executemany | sqlite | 0.680 | 1.858 | 0.640–0.754 | 1.579–2.654 |
| transaction_executemany | duckdb | 217.118 | 468.798 | 212.334–219.616 | 433.776–478.517 |

## Interpretation

The course loop mixes transaction policies: SQLite batches its inserts implicitly, while DuckDB uses one transaction per statement. The matched transaction_loop explicitly batches both engines; transaction_executemany additionally changes the Python API. Compare those rows before attributing the difference only to engine design.

Each lookup timing covers 1,000 statements, not one lookup. A primary key exists in both schemas, but each optimizer chooses its own access strategy; raw plans are retained. executemany still submits parameter sets and is not the same operation as a bulk COPY.

For this small, repeated point-operation workload, use the measured matched-transaction rows to choose an engine. These in-memory results do not prove crash durability, network latency, or multi-user throughput. They do not replace Task 3’s large reporting benchmark.

Project connection: recording one operation completion or changing one improvement-action status is closer to this boundary than scanning all shifts for a report. Keep that operational path in SQLite for the proposed local application.

[All samples, environment and lookup plans](boundary-results.json) · [Script](boundary.py)
