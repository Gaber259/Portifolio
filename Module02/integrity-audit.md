# Module 2 — Task 2: Integrity defects proved with queries

Prepared with AI assistance by executing the queries against the local `Module02/legacy.db`.
The database has 4 machines, 4 part rows, and 4 maintenance jobs; each source row represents a machine, a part record, or a job respectively.
The database was opened read-only and was not repaired or changed.

- [Runnable SQL checks](integrity-checks.sql)
- [Actual outputs, timing measurements, and source fingerprint](integrity-results.txt)

In DB Browser, execute one complete SQL statement at a time. `.timer on` belongs only in the SQLite shell and must be entered on its own line; do not paste it into DB Browser.
Results below preserve returned row order, but no ordering is guaranteed without ORDER BY.

## Defect 1: Orphan maintenance jobs

```sql
SELECT m.job_id, m.machine_name
FROM maint_job m
LEFT JOIN machine x ON m.machine_name = x.machine_name
WHERE x.machine_name IS NULL;
```

**What the query does:** LEFT JOIN retains every job; x is the matching machine. WHERE keeps jobs for which no machine was found.

**Actual result:**

| job_id | machine_name |
| --- | --- |
| 3 | cnc-05 |

**Finding:** The returned job refers to cnc-05, which has no row in machine: 1 of 4 jobs is orphaned.

**Production impact:** Job 3 cannot be attributed to an existing machine or site, leaving maintenance history and site reporting incomplete.

## Defect 2: Duplicate natural part keys

```sql
SELECT part_no, COUNT(*) AS copies
FROM part
GROUP BY part_no
HAVING COUNT(*) > 1;
```

**What the query does:** GROUP BY collects rows sharing a part number; COUNT(*) counts them; HAVING keeps groups containing more than one row.

**Actual result:**

| part_no | copies |
| --- | --- |
| P-1003 | 2 |

**Finding:** P-1003 occurs twice. Both duplicate rows describe the same coolant filter; the intended natural key is not unique.

**Production impact:** Duplicate part keys make references ambiguous and can multiply joined rows, inflating part counts or costs.

## Defect 3: Prices compared as text

```sql
SELECT part_no, unit_price
FROM part
WHERE unit_price < '15';
```

**What the query does:** unit_price has TEXT affinity and '15' is text, so this compares character sequences rather than monetary amounts.

**Actual result:**

| part_no | unit_price |
| --- | --- |
| P-1001 | 12.50 |

**Finding:** Only 12.50 is returned. Both 9.90 rows are wrongly omitted even though 9.90 is less than 15 numerically: text beginning with '9' sorts after text beginning with '1'. The controls below confirm the text storage and the different numeric result.

**Production impact:** Text-based price comparisons exclude cheaper items such as 9.90 from an under-15 filter, producing incorrect purchasing or pricing reports.

## Defect 4: Malformed installation dates

```sql
SELECT machine_name, installed
FROM machine
WHERE installed NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]';
```

**What the query does:** GLOB tests a character pattern; each [0-9] requires one digit and the hyphens must occur at the displayed positions. NOT keeps nonmatching values.

**Actual result:**

| machine_name | installed |
| --- | --- |
| RANDOM-NAME | unknown |

**Finding:** RANDOM-NAME has installed = 'unknown', which fails the required date-shaped pattern. This query checks only the YYYY-MM-DD shape, not calendar validity (for example, 2026-99-99 would pass), and it does not flag NULL dates.

**Production impact:** An unknown installation date prevents reliable machine-age calculations and date-based maintenance scheduling.

## Defect 5: A join against a comma-separated parts list

```sql
SELECT j.job_id, p.description
FROM maint_job j
JOIN part p ON p.part_no = j.parts_used;
```

**What the query does:** JOIN returns matching pairs of rows; ON compares a single part number with the entire parts_used value, without splitting its comma-separated list.

**Actual result:**

| job_id | description |
| --- | --- |
| 2 | Coolant filter |
| 2 | Coolant filter |
| 3 | Ball bearing 6203 |

**Finding:** Job 1 disappears because 'P-1001,P-1002' equals neither individual part number. Job 2 appears twice because P-1003 has two matching rows. Job 3 matches P-1001 even though its machine is missing: this join does not check machines. Job 4 has NULL parts_used and also drops out, but its lack of recorded parts is not evidence of the multi-part-list defect.

**Production impact:** Joining directly on the list silently omits multi-part job 1, understating part usage; duplicate part keys also multiply job 2 in the results.

## Supporting proof for the text comparison and hidden list

These extra checks verify the interpretation of defects 3 and 5; they do not change the database.

### Confirm the storage class

```sql
SELECT part_no, unit_price, typeof(unit_price) AS storage_class
FROM part;
```

| part_no | unit_price | storage_class |
| --- | --- | --- |
| P-1001 | 12.50 | text |
| P-1002 | 48.00 | text |
| P-1003 | 9.90 | text |
| P-1003 | 9.90 | text |

### Numeric comparison control

```sql
SELECT part_no, unit_price
FROM part
WHERE CAST(unit_price AS REAL) < 15;
```

| part_no | unit_price |
| --- | --- |
| P-1001 | 12.50 |
| P-1003 | 9.90 |
| P-1003 | 9.90 |

### Prove that a populated multi-part job has no naive-join match

```sql
SELECT j.job_id, j.parts_used
FROM maint_job j
WHERE j.parts_used IS NOT NULL
  AND j.parts_used LIKE '%,%'
  AND NOT EXISTS (
      SELECT 1 FROM part p WHERE p.part_no = j.parts_used
  );
```

| job_id | parts_used |
| --- | --- |
| 1 | P-1001,P-1002 |

`typeof(unit_price)` shows how SQLite actually stores each value. `CAST(unit_price AS REAL)` converts these valid sample prices for the comparison only; it does not change the stored column or safely validate arbitrary malformed price strings.

The numeric control returns 3 rows, including both copies of the 9.90 coolant filter; the original text comparison returns only 1 row. There are 2 distinct part numbers below 15, with the duplicate defect still present.

The final check selects only populated multi-part lists with no exact part-number match. It returns job 1 and avoids treating job 4's NULL parts list as a failed multi-part match.

The next repair work should address references/keys, duplicate part records, numeric prices, date validation, and a separate job-part relationship table. No repair was performed in this task.
