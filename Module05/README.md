# Module 5 — Normalization and Denormalization

## Learning Goals

From the [course learning goals](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/05-normalization-vs-denormalization.md). Task titles below open the corresponding files or evidence sections.

<a id="lg1"></a>
### LG1 — Dependencies

Derive **functional dependencies** from a relation and identify candidate keys.

**Evidence:** [Round 1 — Functional dependencies and keys](normalization-notes.md#round-1--functional-dependencies)

<a id="lg2"></a>
### LG2 — Normalization

Normalize a relation to **1NF, 2NF, and 3NF**, explaining the anomaly each step removes.

**Evidence:** [Round 2 — Demonstrate anomalies](anomalies.sql) · [Round 3 — Build the normalized schema](normalize.sql)

<a id="lg3"></a>
### LG3 — Denormalization

**Denormalize deliberately** to speed up a hot read path, and predict what it costs on writes and storage.

**Evidence:** [Round 4 — Define the reporting query](report-select.sql) · [Round 5 — Write and storage costs](benchmark-results.md)

<a id="lg4"></a>
### LG4 — Measurement

**Measure** the trade-off: query latency, write cost, and database size — before and after.

**Evidence:** [Rounds 4–5 — Compare reads, writes, and storage](benchmark-results.md)

<a id="lg5"></a>
### LG5 — Decision

Decide, and *defend*, where a schema should sit on the normalization spectrum for a given workload.

**Evidence:** [Round 6 — Recommendation and freshness](recommendation.md) · [Round 7 — Findings and questions](normalization-notes.md#round-7--curiosities-and-gate-questions)

## Module overview

This follows the [HSBI Databases Module 5 studio](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/05-normalization-vs-denormalization.md). All seven rounds have technical artifacts, including a recommendation memo and harvest questions. The optional six-table experiment and DuckDB comparison are included. [Reflection 5](../Reflections/ref05.md) collects the main takeaways.

The experiments use new, disposable databases. The local practice database can be created separately without overwriting an existing file.

## Reproduce the work

Run from the portfolio root with Python 3.14:

```powershell
python -X utf8 Module05/verify.py
python -X utf8 Module05/bench.py

# Create a NEW local database for manual exploration.
python -X utf8 Module05/build.py

# Refresh that database's main reporting table after changing normalized data.
python -X utf8 Module05/refresh_report.py
```

The verification and SQLite benchmark use only the standard library. The optional comparison requires DuckDB; the recorded run used **DuckDB 2.0.0** with one thread, **Python 3.14.8**, and **SQLite 3.53.1**. If DuckDB is missing, the benchmark records that limitation and still completes the SQLite work. An isolated environment was used for the comparison; the portfolio dependency and lock files were not changed.

`build.py --db another-file.db` creates a different practice file. An existing target is rejected. Database files remain excluded by the portfolio's `.gitignore`. Verification and benchmarking overwrite only their named result files beside the scripts.

## [Rounds 1–2 — see it and break it](normalization-notes.md)

[Normalization notes](normalization-notes.md) give the FD list, candidate-key reasoning, cross-check prompt, and distinction between domain assumptions and observed patterns. [Two ER sketches](er-sketches.md) show the original table and the 3NF design side by side.

[anomalies.sql](anomalies.sql) contains an update, insert, and delete example. The [executed evidence](anomaly-results.txt) shows conflicting sites after a partial update, a new part represented by an incomplete job-part row, and a part's price disappearing when its last job is deleted. A separate two-connection example demonstrates that serialized writes do not fix an application's incomplete update logic.

## [Round 3 — build and prove the decomposition](normalize.sql)

[setup.sql](setup.sql) preserves the course's deterministic generator. [normalize.sql](normalize.sql) creates machine, part, job, and job_part with foreign keys enabled. Compared with the course shorthand, text and composite keys explicitly require non-null values, prices must be nonnegative, and the decomposition is transactional.

| Relation | Rows |
| --- | ---: |
| flat_jobpart | 200,000 |
| machine | 50 |
| part | 10 |
| job | 20,000 |
| job_part | 200,000 |
| report_jobpart | 200,000 |

The reconstructed join is checked against all seven source columns, not just the row count. Two-way EXCEPT finds no missing or extra tuples, source job/part pairs are unique, and foreign-key and integrity checks pass. Conflicting job facts fail the migration, while malformed price text is rejected before conversion. [Full proof](normalization-results.txt).

## [Round 4 — compare the reads](benchmark-results.md#dashboard-reads)

The report is created by `CREATE TABLE report_jobpart AS` followed by [report-select.sql](report-select.sql); [lab.py](lab.py) creates the course's `ix_report_machine` index and a refresh metadata row. It is a snapshot of current machine, job, and catalog facts, not an automatically synchronized view.

Both [dashboard queries](queries.sql) return **350 groups totaling 722,610.00**, matching a separate Python calculation in integer cents. The SQL explicitly groups by site as well as machine and technician for portability; site is functionally determined by machine in this fixture. ISO date text is compared directly with the same cutoff value as the course's constant `date('2026-03-01')` expression.

The cutoff is March 1 inclusive. The generated data ends on March 31, but the query has no upper bound; it does not implement a rolling last-90-days period. [Boundary tests](boundary-results.txt) check the cutoff, later dates, equal-priced distinct parts, and empty jobs.

Each read pair is warmed once, then measured five times in alternating order. The initial report used a full machine-index scan and was slower; after dropping that index, the direct table scan was faster. Both paths still needed a temporary B-tree for grouping. [Raw plans](query-plans.txt).

## [Round 5 — price the trade-off](benchmark-results.md#one-site-change--writes)

| Design / experiment | Dashboard median ms | Rows changed for a site move | Table KiB | Table + index KiB | Redundancy |
| --- | ---: | ---: | ---: | ---: | --- |
| 3NF, paired with indexed report | 87.801 | 1 | 3,976 | 7,976 | Current facts stored once per entity |
| Report with machine index | 105.161 | 4,000 | 10,832 | 13,752 | Site, technician, and price repeated |
| 3NF, paired with unindexed report | 106.052 | 1 | 3,976 | 7,976 | Same 3NF schema |
| Report without machine index | 78.793 | 4,000 | 10,832 | 10,832 | Same repeated facts |

One KiB is 1,024 bytes. The report metadata adds 4 KiB. The source staging table and free pages are excluded from each design's totals. Since 3NF remains the source of truth, a deployed cache adds its storage on top of the normalized design.

The indexed site-update comparison touched **1 versus 4,000 rows**, taking medians of **5.234 versus 34.736 ms**, including commit. Each timed update actually changes the site, and restoration happens outside the timer. The normalized read medians differ between pairs despite the same plan, which illustrates why paired measurements and variation matter.

[Full method, every sample, and object sizes](benchmark-results.md) · [Machine-readable evidence](benchmark-results.json).

## [Round 6 — decision and freshness](recommendation.md)

The [seven-sentence recommendation](recommendation.md) keeps the current low-frequency dashboard on the normalized source. A denormalized read can be quicker, but the saved read time does not justify rebuilding the entire report for each request in this workload.

[refresh_report.py](refresh_report.py) supplies a tested cache-maintenance option for a different workload: it replaces the report and updates its successful-refresh timestamp in one transaction. A machine move is shown to leave 4,000 stale report rows until refresh. An injected failure proves the old report and timestamp survive rollback. [Refresh tests](refresh-results.txt).

The refresh command is implemented; no background schedule is installed. A production deployment would also need a shared timezone convention, a freshness policy, and a decision about current catalog cost versus historical price-at-use. The course model has no quantity or historical price field.

## [Round 7 and optional experiments](normalization-notes.md#round-7--curiosities-and-gate-questions)

The [harvest notes](normalization-notes.md#round-7--curiosities-and-gate-questions) collect source-linked curiosities and questions for the next gate exchange.

The optional [extended schema](extended.sql) adds vendor and site dimensions without replacing the main report. Its queries return 3,500 groups with the same total cost. The six-table query took **139.186 ms**, versus **125.815 ms** for the wider report with no secondary index. Both added row width and a different grouping grain contribute to this comparison, so it does not isolate join count alone.

DuckDB's normalized query took **11.847 ms** and its report query **6.100 ms**. Both produced exactly the same base result as SQLite. This shows that a columnar engine can make the normalized read fast enough for this example, not that denormalization can never help. Export and import time are excluded. [DuckDB plans](duckdb-plans.txt) and [comparison method](benchmark-results.md#optional-duckdb-comparison) record the scope.

## Reflection and evidence

[Reflection 5](../Reflections/ref05.md) · [Verification counts and source hashes](verification.json).
