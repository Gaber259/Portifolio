# Module 6a — task notes

## Task 1 — build the history

The starting point is Module 5's existing `report_jobpart` table. Reusing it keeps the machine, technician, site, part, and price distribution consistent with the earlier work. The expanded history is synthetic: it repeats those facts at shifted dates so the later engine comparison has a larger dataset.

### Prediction and transformation

There are 200,000 source rows and ten copies numbered 0 through 9, so the expected result is `200,000 × 10 = 2,000,000` rows. The cross join pairs every original row with every copy number.

For copy `k`, the new job identifier is `job_id + k × 1,000,000`, and the date is shifted by `k × 91` days. The other five fields remain unchanged. The original identifiers range below 1,000,000, so the offset keeps different copies' jobs separate. Copy 0 preserves the original identifiers and dates.

### Executed results

| Measurement | Original report / CSV | Expanded SQLite history |
| --- | ---: | ---: |
| Rows | 200,000 | 2,000,000 |
| First date | 2026-01-01 | 2026-01-01 |
| Last date | 2026-03-31 | 2028-06-27 |
| Sum of all part prices | 2,100,000.00 | 21,000,000.00 |
| File size | CSV: 10,805,002 bytes | Database: 112,685,056 bytes |

These totals use the entire dataset; Module 5's dashboard total used a date filter. The file sizes describe the two outputs of Task 1, which have different row counts, so they are not a storage-efficiency comparison.

Actual command output:

```text
source rows : 200,000
history rows: 2,000,000
history dates: 2026-01-01 to 2028-06-27
csv rows    : 200,000
csv bytes   : 10,805,002 (UTF-8)
```

The CSV deliberately contains the original rows. Task 2 will apply the same expansion in DuckDB. Exporting the expanded history at this point would cause Task 2's ten-copy transformation to produce 20 million rows. Explicit UTF-8 preserves names such as Gütersloh when the CSV is read on another system.

### Verification

[verify_prepare.py](verify_prepare.py) completed **11 checks**. It independently uses Python date arithmetic to compare all seven fields of every history row with the expected source copy. It also reads the CSV back as UTF-8 and compares all 200,000 rows with the original table. These checks cover the full contents and repeated-row counts, in addition to the summary totals.

SQLite's `quick_check` passed. A second preparation attempt was rejected and left the database, CSV, and evidence unchanged. The source database is attached read-only, and its file hash matches the value recorded before preparation. Module 5's source files also still match its earlier 37-check verification record.

[Build metadata](prepare-results.json) records counts, dates, integer-cent totals, file sizes, and checksums. [Verification evidence](task1-checks.json) records the checks and date experiments.

### Date-shift questions

Changing the interval to 90 days keeps the row count at 2 million but moves the final date nine days earlier, to **18 June 2028**. This source covers 90 consecutive days. Shifting each copy by 91 days leaves one missing day between neighbouring copies: nine gaps across the full history. A 90-day shift removes those gaps. Python date calculations checked both complete date sets, and the 90-day script option was also run against a disposable fixture.

A fixed 91-day interval is exactly 13 weeks, not always a calendar quarter. Adding one month follows calendar-month rules and has a variable length. In the executed SQLite examples, 1 January plus one month became 1 February, while 1 February plus one month became 1 March. An end-of-month case needs particular care: `date('2026-01-31', '+1 month')` returned **2026-03-03** under SQLite's default handling, whereas adding 91 days returned **2026-05-02**.

Task 1 establishes a reproducible input for the conversion below.

## Task 2 — convert to Parquet

[to_parquet.py](to_parquet.py) reads the original 200,000-row CSV using DuckDB and explicit UTF-8 encoding. Job identifiers become BIGINT, descriptive fields remain VARCHAR, prices become DOUBLE, and dates become DATE. `source_rows AS r` gives the source table the alias used in expressions such as `r.job_id`. A cross join with `range(0, 10)` applies the same job offsets and date shifts recorded by Task 1.

The result is written with `COPY ... TO ... (FORMAT PARQUET, COMPRESSION SNAPPY)`. The input CSV checksum must match the Task 1 evidence before conversion. SQLite is opened read-only, and the database and CSV hashes are unchanged afterwards.

| Measurement | SQLite history | Parquet |
| --- | ---: | ---: |
| Rows | 2,000,000 | 2,000,000 |
| Sum of part prices | 21,000,000.00 | 21,000,000.00 |
| Date range | 2026-01-01 to 2028-06-27 | 2026-01-01 to 2028-06-27 |
| File bytes | 112,685,056 | 2,324,600 |

All seven fields of every row matched after sorting by job and part, including repeated values and names containing umlauts. The file-size ratio is **48.48**, and the Parquet metadata reports **Snappy compression and 17 row groups**. [Full results, schema, and hashes](parquet-results.json).

### Why the Parquet file is smaller

Parquet groups values by column and compresses them. This dataset repeats machine names, sites, technicians, and parts many times, which makes it particularly compressible. The SQLite file uses its row-oriented database format. The measured ratio applies to this data and these settings; it is not a general guarantee for every dataset. DuckDB can also read only the Parquet columns a query needs. [DuckDB Parquet documentation](https://duckdb.org/docs/2.0/data/parquet/overview).

### Same data, not just the same count

A matching row count and total are useful checks, but a changed site or technician could preserve both. The script therefore compares the entire sorted datasets and records a SHA-256 digest of the common row representation: UTF-8 JSON arrays with ISO date strings and one LF separator per row.

If the SQLite file later disappears, the saved row digest provides a reference for checking the Parquet contents, provided the evidence is retained and trusted. The Parquet file checksum separately identifies that particular binary file. SQLite and Parquet file checksums are not expected to match because the storage formats differ.

The retained CSV, preparation settings, scripts, and recorded Python/DuckDB versions allow another person to rebuild the logical dataset. File bytes can differ across engine versions or writer settings even when the rows match. Task 2 verifies conversion and storage size; Task 3 below measures query performance.

## Task 3 — compare query performance

The dashboard groups by machine, site, and technician and sums part prices after the inclusive 1 January 2026 cutoff. All current history rows meet that cutoff. The monthly report groups by calendar month and machine, counts job-part rows, and sums prices. COUNT(*) does not count distinct jobs because each job has multiple parts.

One correction was necessary in the course example: SQLite requires `strftime('%Y-%m', done_on)`, while DuckDB accepts `strftime(done_on, '%Y-%m')`. The date-first form returned NULL in SQLite, which would merge different months into the wrong groups. A small fixture checked the cutoff boundary, separate months, and duplicate rows against hand-calculated results in both engines.

### Results and method

| Query | Groups | SQLite median | DuckDB median | SQLite / DuckDB |
| --- | ---: | ---: | ---: | ---: |
| Dashboard | 350 | 2,447.334 ms | 62.108 ms | 39.40 |
| Monthly | 1,500 | 2,831.919 ms | 188.032 ms | 15.06 |

Both reports total 21,000,000.00. Every warm-up and measured result matched an independent Python aggregation using integer cents. The inputs matched Task 2's file hashes and remained unchanged. [All samples, ranges, and limitations](race-results.md) and [raw settings and SQL](race-results.json) are retained.

There was one untimed warm-up per engine/query and five measured runs with alternating execution order. Timing includes query execution and fetching all results, but excludes validation, sorting for comparison, hashing, and conversion. DuckDB used one thread, unlike the 12-thread conversion run. SQLite was opened read-only with statement caching disabled. The Python reference scan and warm-ups already read the files, so these are warm-cache measurements, not cold-start measurements.

### Interpretation

DuckDB reading Parquet was faster for these two broad aggregations. The comparison also changes storage format and date representation, so the ratios cannot be attributed solely to the engine. A selective indexed lookup is a different workload and still needs its own measurement in Task 5.

The monthly query formats a date for each input row and groups into more result groups. It took longer in both engines, but this experiment does not isolate date-formatting cost from grouping, sorting, and result fetching. A separate date_trunc comparison could investigate that question; it was not run here.

Repeated measurements and medians reduce the influence of occasional slow runs, but do not remove caching effects or background activity. Task 4 below inspects query plans before drawing more detailed conclusions about execution.

## Task 4 — inspect the plans

[The full plan explanation](plan-notes.md) connects the measured operators to Task 3. The exact reporting SQL still returns matching results in both engines, and the source files and benchmark evidence are unchanged.

The DuckDB dashboard scan projects four columns and outputs 2,000,000 rows. HASH_GROUP_BY reduces them to 350 groups and is the largest measured operator at 40.570 ms, compared with 12.717 ms for the scan. The small number of output groups does not mean grouping is cheap: every input row contributes to an aggregate.

The monthly scan projects three columns. Its largest operator is the projection calculating the month for 2,000,000 rows, at 108.969 ms. Grouping produces 1,500 rows at 47.099 ms; the final sort takes 0.226 ms. These are individual JSON-profile observations, not repeated benchmark medians.

SQLite shows SCAN report_history and USE TEMP B-TREE FOR GROUP BY for both queries, with no operator timings. The SELECT * experiment confirms the prediction that all seven columns are projected while the scan still outputs two million rows. All three DuckDB scans visit all 17 Parquet row groups.

The useful distinction is between a chosen access strategy and measured execution. Both help explain the earlier timing gap, but neither proves that DuckDB will win individual writes or selective lookups. Those are the next task. The notes include points for discussion without claiming that a pod discussion has already happened.

## Task 5 — find the workload boundary

[The repeated benchmark](boundary-results.md) shows that the analytical winner is not the point-operation winner. For 1,000 inserts inside one explicit transaction, SQLite took 1.385 ms and DuckDB 492.975 ms; 1,000 subsequent lookups took 1.845 and 479.192 ms. All rows and returned values matched the deterministic input, and a missing key returned no row.

The course example mixes SQLite's implicit batch transaction with DuckDB's per-statement autocommit. The script retains that comparison but adds matched explicit transactions before drawing conclusions. With executemany and one transaction, insert medians became 0.680 ms for SQLite and 217.118 ms for DuckDB. Batching helps, but repeated point statements remain expensive in this DuckDB/Python setup. It is not a bulk COPY, and no disk flush cost was measured because both stores were in memory.

For Kortmann, DuckDB is the wrong choice for the measured path of frequent individual operational writes and keyed reads. Keep those in SQLite and move large historical reporting to the analytical copy. In the proposed production-line project, an operator recording one completed operation belongs on the operational path. Reporting across many shifts is a separate workload. This conclusion is limited to the tested versions, sizes, and transaction policies; the application would have to accumulate rows and submit larger batches to change the workload itself.

## Task 6 — make the decision

[The seven-sentence memo](memo.md) separates historical aggregates from operational writes and gives both before/after reporting numbers. The accepted cost is an extra maintained copy and a defined delay. A stale report labelled as current is worse than a slower accurate report for a production decision; a clearly dated historical report can tolerate a known delay. The reporting maintainer is a proposed role, not an assignment agreed with a teammate. Reading the memo aloud and discussing it with a neighbouring pod remain classroom activities, not claimed events.

## Task 7 — core compression homework

The local ZSTD copy is 1,384,158 bytes versus 2,324,600 for Snappy, a 40.46% reduction. All seven fields of all two million rows match SQLite and the canonical content hash recorded by Task 2. Both inputs stayed unchanged. The retained [JSON evidence](compression-results.json) records the codec, sizes, dates, totals, checksums, and full-content comparison. The conversion took 889.714 ms in one run; this is not a repeated performance claim and no read-speed advantage was measured.

The memo now explains a proposed consistent-snapshot refresh, validation before file replacement, and independent detection of missed runs. No scheduler has been installed. The optional intense-track pipeline and S1/S2 were not selected; the required compression and refresh paragraph are complete. [Reflection](../Reflections/ref06a.md).
