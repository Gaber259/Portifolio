# Module 6a — The Analytical Engine

## Learning Goals

From the [course learning goals](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/06a-duckdb-analytical-engine.md). Task titles below open the corresponding files or evidence sections.

<a id="lg1"></a>
### LG1 — Conversion

Move a table out of SQLite into **Parquet** reproducibly, from a script.

**Evidence:** [Task 1 — Build the history](prepare.py) · [Task 2 — Convert to Parquet](to_parquet.py)

<a id="lg2"></a>
### LG2 — Benchmarking

Run the **same aggregate** in SQLite and DuckDB and report the difference honestly (interleaved runs, median).

**Evidence:** [Task 3 — Compare query performance](race.py) · [Verified timing results](race-results.md)

<a id="lg3"></a>
### LG3 — Profiling

Read **`EXPLAIN ANALYZE`** and name the operator and row count that dominate.

**Evidence:** [Task 4 — Inspect the plans](plan.py) · [Operator explanation](plan-notes.md)

<a id="lg4"></a>
### LG4 — Boundary

State, with a number, **where DuckDB is the wrong engine**.

**Evidence:** [Task 5 — Measure inserts and lookups](boundary.py) · [Boundary results](boundary-results.md)

<a id="lg5"></a>
### LG5 — Freshness

Recommend **what moves to the analytical copy** and how that copy stays fresh.

**Evidence:** [Task 6 — Write the recommendation](memo.md) · [Task 7 — Compression experiment](compression.py) · [Task 7 — Refresh requirements](memo.md#task-7--compression-and-refresh-detail)

This module follows the [DuckDB studio](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/06a-duckdb-analytical-engine.md). The work is being completed one task at a time.

| Task | Status | Evidence |
| --- | --- | --- |
| [1 — Build the history](prepare.py) | Complete and reviewed | [Notes](duckdb-notes.md) · [Preparation script](prepare.py) · [Build results](prepare-results.json) · [11 checks](task1-checks.json) |
| [2 — Convert to Parquet](to_parquet.py) | Complete and verified | [Conversion script](to_parquet.py) · [Matching contents and file sizes](parquet-results.json) · [Notes](duckdb-notes.md#task-2--convert-to-parquet) |
| [3 — Compare query performance](race.py) | Complete and reviewed | [Benchmark](race.py) · [Timings and correctness](race-results.md) · [Raw results](race-results.json) |
| [4 — Inspect the plans](plan.py) | Complete and reviewed | [Explanation](plan-notes.md) · [Script](plan.py) · [DuckDB plans](duckdb-plans.txt) · [SQLite plans](sqlite-plans.txt) · [Raw profiles](plan-results.json) |
| [5 — Measure inserts and lookups](boundary.py) | Complete; publication authorized | [Script](boundary.py) · [Results and controls](boundary-results.md) · [Samples](boundary-results.json) |
| [6 — Write the recommendation](memo.md) | Complete; publication authorized | [Seven-sentence memo](memo.md) |
| [7 — Core homework: compression and refresh](compression.py) | Complete; publication authorized | [Script](compression.py) · [Full-content comparison](compression-results.json) · [Refresh paragraph](memo.md#task-7--compression-and-refresh-detail) |

## [Task 1](prepare.py)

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

## [Task 2](to_parquet.py)

Run after Task 1, in a Python environment with DuckDB installed:

```powershell
python -X utf8 Module06a/to_parquet.py
```

DuckDB reads the original CSV with explicit column types and expands it into a Snappy-compressed Parquet file. The script compares the row count, date range, price totals, and every field of all 2,000,000 rows with the SQLite history. Paths and expansion values use bound parameters, and SQLite is opened read-only.

The Parquet file is 2,324,600 bytes versus 112,685,056 bytes for the SQLite history: a size ratio of 48.48. Both contain a price total of 21,000,000.00. The run used DuckDB 2.0.0 with its configured 12 threads. This is conversion and correctness evidence; query benchmarking starts in Task 3.

Existing outputs are refused. Use `--output-dir "$env:TEMP\module06a-parquet-rerun"` for a separate rebuild, or `--input-dir` to select another complete Task 1 output directory. The Parquet file stays local and is ignored by Git.

## [Task 3](race.py)

Run after Task 2 in the same Python environment:

```powershell
python -X utf8 Module06a/race.py
```

The benchmark runs the dashboard and monthly reports over the 2,000,000-row inputs. Each engine has one warm-up per query followed by five measured runs, alternating which engine goes first. DuckDB uses one thread for this baseline. Every result is checked against an independent Python aggregation, with additional cutoff, month-boundary, and duplicate-row fixtures. Input hashes must match Task 2 and remain unchanged afterwards.

SQLite/DuckDB medians were 2,447.334/62.108 ms for the dashboard and 2,831.919/188.032 ms for the monthly report. These compare warm SQLite database reads with DuckDB reading compressed Parquet, excluding preparation and conversion. The monthly SQL uses each engine's correct date-function argument order and counts job-part rows. See [the full measurements and limitations](race-results.md).

Rerunning replaces the two benchmark result files. Task 3 was reviewed and published on 2 December 2026 as `37473fe`.

## [Task 4](plan.py)

```powershell
python -X utf8 Module06a/plan.py
```

The script captures SQLite access plans and DuckDB EXPLAIN ANALYZE output for both Task 3 queries, then profiles SELECT * to demonstrate the change from selected columns to all seven. It verifies the reporting results against Task 3 hashes and checks that the inputs and existing benchmark evidence remain unchanged.

The dashboard's largest measured DuckDB operator was hash grouping (40.570 ms); the monthly report's was the projection computing the month (108.969 ms). Both scanned all 2,000,000 rows. See [the explanation and limitations](plan-notes.md). Text and JSON profiles come from separate executions; rerunning replaces the three generated plan files and requires reviewing the recorded timings in the notes. The parser targets DuckDB 2.0's JSON profile format.

Task 4 was reviewed and approved for publication on 2 December 2026.

## [Task 5](boundary.py)

Run `python -X utf8 Module06a/boundary.py`. Fresh in-memory databases compare 1,000 point inserts and lookups with five alternating runs after warm-up. The course transaction policies are recorded separately from matched explicit transactions and the executemany variant. Every stored row and lookup result is checked, including a missing key. Rerunning replaces the two boundary result files.

With matched transactions, SQLite/DuckDB insert medians were 1.385/492.975 ms and lookup medians 1.845/479.192 ms. DuckDB executemany reduced insertion to 217.118 ms; SQLite took 0.680 ms. This reverses the reporting result for the tested workload, without claiming disk durability or network performance. The run used Python 3.14.8, SQLite 3.53.1 and DuckDB 2.0.0 with one thread.

## [Task 6](memo.md)

[The memo to Lea and Yasmin](memo.md) uses the recorded reporting, storage, and point-operation measurements. It proposes an owned, validated after-shift refresh and visible freshness information. A one-day-old copy is acceptable only for a clearly dated historical report, not a live operational decision. No scheduler or monitoring service has been installed.

## [Task 7 and completion](compression.py)

Run `python -X utf8 Module06a/compression.py` after Task 2. Existing output files are refused; use `--output-dir` with a new directory for another run. The local ZSTD file is ignored by Git. It is 1,384,158 bytes, 40.46% smaller than Snappy. The script compares all fields of all two million rows against SQLite and the Task 2 logical digest, checks the codec, and verifies unchanged source files. It writes `compression-results.json` beside the new Parquet file.

The [memo's additional paragraph](memo.md#task-7--compression-and-refresh-detail) covers refresh ownership, validation, freshness, and silent failure. [Reflection 6a](../Reflections/ref06a.md) records the lessons and limitations. All seven core technical tasks are complete; live pod discussions remain personal classroom activities. Optional S1/S2 and the intense-track refresh pipeline were not selected. S3 is included through the core compression homework.
