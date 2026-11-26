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

Task 1 establishes a reproducible input for the next task. No Parquet conversion or engine benchmark has been run for Module 6 yet.
