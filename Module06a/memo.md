# Task 6 — memo to Lea Winter and Yasmin Kaya

Move the historical month-end and dashboard aggregates to a Parquet reporting copy queried by DuckDB, while keeping current jobs, sensor ingestion, corrections, and individual lookups in SQLite.
On our 2,000,000-row fixture, dashboard median time fell from 2,447.334 ms to 62.108 ms and monthly reporting from 2,831.919 ms to 188.032 ms, with matching results in both engines ([Task 3](race-results.md)).
The Snappy Parquet file occupies 2,324,600 bytes, compared with 112,685,056 bytes for the SQLite history, although this repeated synthetic dataset is particularly compressible ([Task 2](parquet-results.json)).
I propose an after-shift refresh owned by the reporting maintainer: export a consistent snapshot of the current SQLite history into a temporary Parquet file, verify its contents, then replace the published copy only after validation succeeds.
The reporting screen should display the source snapshot time, and an independent freshness check should alert the maintainer and mark a report stale when the expected refresh is missed; a day-old copy must not be presented as current production.
Keep single-row operational writes in SQLite: for 1,000 inserts in matched explicit transactions, SQLite took 1.385 ms versus DuckDB's 492.975 ms, and the corresponding lookup totals were 1.845 ms versus 479.192 ms ([Task 5](boundary-results.md)).
This recommends separating workloads, not replacing the operational database, and the refresh schedule, monitoring, and application freshness display are proposals rather than deployed services.
