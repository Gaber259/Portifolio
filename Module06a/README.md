# Module 6a — The Analytical Engine

This module follows the [DuckDB studio](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/06a-duckdb-analytical-engine.md). The work is being completed one task at a time.

| Task | Status | Evidence |
| --- | --- | --- |
| 1 — Build the history | Complete and reviewed | [Notes](duckdb-notes.md) · [Preparation script](prepare.py) · [Build results](prepare-results.json) · [11 checks](task1-checks.json) |
| 2 — Convert to Parquet | Not started | |
| 3 — Compare query performance | Not started | |
| 4 — Inspect the plans | Not started | |
| 5 — Measure inserts and lookups | Not started | |
| 6 — Write the recommendation | Not started | |

## Task 1

The input is the existing `Module05/normalize.db` database. Its 200,000 reporting rows are copied ten times into `history.db`. Each copy shifts the date by another 91 days and adds another 1,000,000 to the job identifier. The CSV contains the original 200,000 rows for Task 2 to expand independently.

From the portfolio root, using Python 3.14:

```powershell
python -X utf8 Module06a/prepare.py
python -X utf8 Module06a/verify_prepare.py
```

The preparation script refuses existing output files. To rebuild into a separate directory:

```powershell
python -X utf8 Module06a/prepare.py --output-dir "$env:TEMP\module06a-rerun"
```

The verification command checks the default `Module06a` outputs. It compares every history row and CSV row with the original source and checks overwrite protection. Both scripts use the Python standard library; DuckDB is introduced in Task 2.

The database and CSV remain local and are ignored by Git. The recorded run used Python 3.14.8 and SQLite 3.53.1 on 26 November 2026.
