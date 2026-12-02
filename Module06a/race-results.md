# Task 3 - SQLite and DuckDB query benchmark

Run UTC: 2026-12-02T21:23:35.748769+00:00
Python 3.14.8; SQLite 3.53.1; DuckDB 2.0.0 (1 thread).

Warm local reads; one untimed warm-up per query/engine; alternate which engine runs first. Time execute+fetchall. Oracle, sorting, validation, hashes, export and conversion excluded. SQLite statement cache disabled. No ANALYZE or schema changes.

Both engines match an independent Python integer-cent aggregation on every measured run.

| Query | Result groups | SQLite median ms | DuckDB median ms | Ratio |
| --- | ---: | ---: | ---: | ---: |
| dashboard | 350 | 2447.334 | 62.108 | 39.40x |
| monthly | 1,500 | 2831.919 | 188.032 | 15.06x |

## All measured samples

| Query / engine | Samples ms | Min-max ms |
| --- | --- | --- |
| dashboard / sqlite | 2474.717, 2394.466, 2775.767, 2447.334, 2307.811 | 2307.811-2775.767 |
| dashboard / duckdb | 61.808, 65.477, 65.147, 54.309, 62.108 | 54.309-65.477 |
| monthly / sqlite | 2889.875, 2831.919, 2775.319, 2712.876, 2930.677 | 2712.876-2930.677 |
| monthly / duckdb | 210.186, 188.996, 176.462, 174.375, 188.032 | 174.375-210.186 |

## Correctness and interpretation

- Both queries total 21,000,000.00 on this fixture. The dashboard cutoff includes all current history rows.
- Monthly COUNT(*) means job-part rows, not distinct jobs. The history contains 2,000,000 such rows.
- SQLite needs strftime('%Y-%m', done_on). The course date-first expression silently returns NULL in SQLite; DuckDB uses strftime(done_on, '%Y-%m').
- This compares the existing SQLite row store with the compressed Parquet path in DuckDB, including their different date representations; it does not isolate only the engine.
- These warm timings exclude preparation and conversion. Ratios depend on the machine, workload, cache, storage layout, and thread setting.
- A median limits outlier influence but does not eliminate measurement noise. The complete sample ranges are shown above.

[Raw settings, SQL, samples and result hashes](race-results.json) · [Executable benchmark](race.py)

[SQLite date-function argument order](https://www.sqlite.org/lang_datefunc.html)
