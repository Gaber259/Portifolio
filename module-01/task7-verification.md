# Module 1 — Task 7: AI-query verification

New technical verification prepared with assistant help. This records actual executions; it does not claim the student independently performed them.

## Exact prompt used for this exercise

> Here is my SQLite table: readings(ts TEXT, machine TEXT, temp_c REAL, vib_rms REAL, spindle_load REAL). Write a query that returns, for each machine, the average spindle load for readings taken overnight (after 18:00), ordered by average load descending.

## Initial AI-generated query

```sql
SELECT machine, AVG(spindle_load) AS avg_load -- Show the machine and its average spindle load; AS names the calculated column avg_load.
FROM readings -- Read the stored machine measurements from the readings table.
WHERE time(ts) >= '18:00:00' -- Extract the clock time from ts and keep readings at 18:00 or later, including 18:00.
GROUP BY machine -- Group readings by machine so AVG is calculated separately for each machine.
ORDER BY avg_load DESC; -- Sort the averages from highest to lowest; the semicolon ends this SQL statement.
```

| machine | avg_load |
| --- | --- |
| cnc-03 | 60.433166666666665 |
| cnc-01 | 60.36704861111111 |
| cnc-02 | 60.355868055555554 |

Measured execution + fetch: `0.315006400` seconds.

## Break it: clarify the time window

The prompt is ambiguous: "after 18:00" can mean evening-only, while "overnight" can include the hours after midnight. The initial query answers the evening-only interpretation. It excludes early-morning readings.

For the revised query, overnight is explicitly defined as **18:00 inclusive to 06:00 exclusive**. This is an interpretation chosen for the verification exercise, not an additional rule stated by the lecturer.

```sql
SELECT machine, AVG(spindle_load) AS avg_load -- Show the machine and its average spindle load; AS names the calculated column avg_load.
FROM readings -- Read the stored machine measurements from the readings table.
WHERE time(ts) >= '18:00:00' -- Extract the clock time from ts and keep readings at 18:00 or later, including 18:00.
   OR time(ts) < '06:00:00' -- Also keep readings before 06:00; OR accepts either period, and 06:00 itself is excluded.
GROUP BY machine -- Group readings by machine so AVG is calculated separately for each machine.
ORDER BY avg_load DESC; -- Sort the averages from highest to lowest; the semicolon ends this SQL statement.
```

| machine | avg_load |
| --- | --- |
| cnc-02 | 60.20530902777777 |
| cnc-03 | 60.20245833333333 |
| cnc-01 | 60.184864583333336 |

Measured execution + fetch: `0.564493500` seconds.

## Membership counts

| machine | evening_rows | overnight_rows |
| --- | --- | --- |
| cnc-01 | 14400 | 28800 |
| cnc-02 | 14400 | 28800 |
| cnc-03 | 14400 | 28800 |

## Boundary test

A separate in-memory table was populated with the six boundary times below. 1 means included; 0 means excluded. No fixture rows were inserted into telemetry.db.

```sql
SELECT time(ts) AS time_of_day, -- Extract the test timestamp clock time and name this result column time_of_day.
            time(ts) >= '18:00:00' AS initial_includes, -- Return 1 for an evening time and 0 otherwise; name the flag initial_includes.
            (time(ts) >= '18:00:00' OR time(ts) < '06:00:00') AS revised_includes -- Return 1 inside the defined overnight window and 0 outside it; name the flag revised_includes.
            FROM boundary ORDER BY rowid; -- Read the test rows in insertion order; the semicolon ends the statement.
```

| time_of_day | initial_includes | revised_includes |
| --- | --- | --- |
| 17:59:59 | 0 | 0 |
| 18:00:00 | 1 | 1 |
| 23:59:59 | 1 | 1 |
| 00:00:00 | 0 | 1 |
| 05:59:59 | 0 | 1 |
| 06:00:00 | 0 | 0 |

## EXPLAIN QUERY PLAN

### Initial query

```sql
EXPLAIN QUERY PLAN -- Show how SQLite plans to execute the following query, rather than returning its data results.
SELECT machine, AVG(spindle_load) AS avg_load -- Show the machine and its average spindle load; AS names the calculated column avg_load.
FROM readings -- Read the stored machine measurements from the readings table.
WHERE time(ts) >= '18:00:00' -- Extract the clock time from ts and keep readings at 18:00 or later, including 18:00.
GROUP BY machine -- Group readings by machine so AVG is calculated separately for each machine.
ORDER BY avg_load DESC; -- Sort the averages from highest to lowest; the semicolon ends this SQL statement.
```

| id | parent | notused | detail |
| --- | --- | --- | --- |
| 7 | 0 | 216 | SCAN readings |
| 12 | 0 | 0 | USE TEMP B-TREE FOR GROUP BY |
| 51 | 0 | 0 | USE TEMP B-TREE FOR ORDER BY |

### Revised query

```sql
EXPLAIN QUERY PLAN -- Show how SQLite plans to execute the following query, rather than returning its data results.
SELECT machine, AVG(spindle_load) AS avg_load -- Show the machine and its average spindle load; AS names the calculated column avg_load.
FROM readings -- Read the stored machine measurements from the readings table.
WHERE time(ts) >= '18:00:00' -- Extract the clock time from ts and keep readings at 18:00 or later, including 18:00.
   OR time(ts) < '06:00:00' -- Also keep readings before 06:00; OR accepts either period, and 06:00 itself is excluded.
GROUP BY machine -- Group readings by machine so AVG is calculated separately for each machine.
ORDER BY avg_load DESC; -- Sort the averages from highest to lowest; the semicolon ends this SQL statement.
```

| id | parent | notused | detail |
| --- | --- | --- | --- |
| 7 | 0 | 216 | SCAN readings |
| 15 | 0 | 0 | USE TEMP B-TREE FOR GROUP BY |
| 54 | 0 | 0 | USE TEMP B-TREE FOR ORDER BY |

The plans show `SCAN readings`: SQLite reads the table for this aggregation. Temporary structures may be used for grouping and sorting. A full scan is an execution strategy, not itself proof that the result is wrong.

## Verification findings

Both queries execute and return one average per machine in descending order. The initial query considers only evening rows; the revised query also includes the early-morning period under the explicitly defined overnight window. Independent CSV calculations matched both sets of averages. Boundary tests confirmed that 18:00 is included and 06:00 is excluded by the revised query.

## Personal verification paragraph — still to write

After reviewing or repeating the checks, write a short paragraph in your own words explaining what the AI query got right, how you interpreted overnight, and how you checked its results. The technical record above is not a substitute for that personal explanation.

## Reproduce the technical checks

```bash
uv run python module-01/verify_task6_7.py
```

This replaces these generated evidence files and leaves the source database unchanged.

## Source and timing notes

Executed at (UTC): `2026-10-29T08:22:16+00:00`.
SQLite: `3.53.1`.
Source: `module-01/generate_telemetry.py/telemetry.db`, opened read-only.
Database SHA-256: `01d59453aefbadeea198f466f8dce63bc6f40bbfbe0c7263a4bc91d49f708963`.
Timings are one local wall-clock measurement of execution plus fetching, not SQLite shell timer output or a benchmark.
The rows are synthetic course data. Their timestamps have no declared timezone.
