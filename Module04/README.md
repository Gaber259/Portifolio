# Module 4 — Data Integrity, Constraints and Edge Triggers

## Learning Goals

From the [course learning goals](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/04-integrity-constraints-and-triggers.md). Task titles below open the corresponding files or evidence sections.

<a id="lg1"></a>
### LG1 — Constraints

Create tables with the full constraint toolkit: `NOT NULL`, `UNIQUE`, `CHECK`, `PRIMARY KEY`, `FOREIGN KEY`, and `STRICT` typing.

**Evidence:** [Task 1 — Prove the constraints](constraint-results.txt) · [Table definitions](setup.sql)

<a id="lg2"></a>
### LG2 — Derivation

Use **generated columns** to derive values at the engine instead of in application code.

**Evidence:** [Task 1 — Define the generated column](setup.sql) · [Generated-column checks](constraint-results.txt)

<a id="lg3"></a>
### LG3 — Triggers

Write **triggers** that enforce domain rules and maintain audit/rollup tables automatically.

**Evidence:** [Task 3 — Alarms and audit triggers](triggers.sql) · [Task 5 — BEFORE/AFTER experiment](timing-variant-results.txt)

<a id="lg4"></a>
### LG4 — Ingestion

Use **DML** correctly — including `UPSERT` (`ON CONFLICT`) for idempotent edge ingestion.

**Evidence:** [Task 2 — Replay-safe ingestion](ingest.py) · [Double-run evidence](ingestion-results.txt)

<a id="lg5"></a>
### LG5 — Access

Reason about **access control (DCL)**: who may read or write, and how that maps from server `GRANT`s to an embedded, local-first world.

**Evidence:** [Task 4 — Access control](access-control.md)

## Module description

This module follows the [HSBI Databases Module 4 assignment](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/04-integrity-constraints-and-triggers.md). It uses machine telemetry to test which rules SQLite enforces and which problems remain outside those rules. The technical lab tasks and optional trigger-timing exercise are implemented, with raw outputs saved alongside the scripts.

The baseline keeps the course schema and trigger behavior. [hardening.sql](hardening.sql) contains separate, optional improvements so the original behavior and the fixes can be compared. [Reflection 4](../Reflections/ref04.md) brings together the main takeaways.

## Run the work

From the portfolio root, using Python 3.14:

```powershell
# Reproduce evidence in disposable databases; leave any existing edge.db alone.
python -X utf8 Module04/verify.py
python -X utf8 Module04/bench.py

# Create a NEW local course database, then replay the same CSV.
python -X utf8 Module04/ingest.py --init
python -X utf8 Module04/ingest.py

# Optional: create a separate database with the trigger improvements.
python -X utf8 Module04/ingest.py --init --harden --db Module04/edge-hardened.db
python -X utf8 Module04/ingest.py --db Module04/edge-hardened.db
```

`--init` refuses to overwrite an existing file. The scripts use only the Python standard library and SQLite 3.37 or later. The evidence was executed on Python **3.14.8**, SQLite **3.53.1**, and Windows. The file-attribute test expects an ordinary user whose writes are subject to the file's read-only setting; elevated Unix identities may bypass permission bits.

The existing `.gitignore` excludes the local `.db` files. `verify.py` replaces its six result logs and `verification.json`; `bench.py` replaces the two trigger-cost files. Timings and error wording may differ on another SQLite build.

## Setup and pod-study acceptance test

[setup.sql](setup.sql) defines the two STRICT tables, including the course's generated `energy_j` expression. The ingestion initializer also loads the natural-key index, alarm/audit tables and triggers, health view, and two sample sensors. Setup uses plain CREATE statements, rather than deleting old tables.

The unconstrained scratch table accepts all five test rows, including a temperature of 9000, the text `hot` in a REAL-affinity column, an invalid metric, missing values, and a negative identifier. The constrained version rejects invalid types, missing required values, out-of-range values, and duplicate IDs. Two useful exceptions are demonstrated: CHECK alone accepts NULL, and STRICT permits a numeric string that can be converted without loss.

Evidence: [acceptance-results.txt](acceptance-results.txt) · [Integrity notes and discussion questions](integrity-notes.md).

## [Task 1 — prove the constraints](constraint-results.txt)

| Input or operation | Observed rejection |
| --- | --- |
| Value `9000` | `CHECK constraint failed: value >= -273.15 AND value <= 5000` |
| Value `'hot'` | `cannot store TEXT value in REAL column reading.value` |
| Reading for sensor 99 | `FOREIGN KEY constraint failed` |
| Second sensor for `cnc-01` + `temp_c` | `UNIQUE constraint failed: sensor.machine_id, sensor.metric` |
| NULL reading value | `NOT NULL constraint failed: reading.value` |
| Interval 0 | `CHECK constraint failed: interval_s > 0` |

The valid row produces `energy_j = 41.5 × 1 = 41.5`. Writing directly to that generated column is rejected. Both allowed range endpoints pass, and values immediately outside them fail. The log also includes primary-key rejection, a missing timestamp, and deletion of a referenced sensor.

**Units matter:** `energy_j` is retained as the course column name, but temperature × seconds is not energy in joules. Power in watts × seconds would produce joules. The generated expression proves consistent calculation, not a correct physical model for these particular metrics.

Evidence: [Every statement, bound value, and exact error](constraint-results.txt).

## [Task 2 — replay-safe ingestion](ingest.py)

[replay-key.sql](replay-key.sql) makes `(sensor_id, ts)` unique. [upsert.sql](upsert.sql) uses that conflict target to update the existing value. [ingest.py](ingest.py) reads the [sample CSV](readings.csv), enables foreign keys on its connection, validates finite numeric values and canonical timestamps, and calls `executemany` with bound parameters inside one transaction.

| Step | Reading count |
| --- | ---: |
| Initial reading at 41.5 | 1 |
| Replay with corrected value 41.7 | 1 |
| First six-row CSV run | 6 |
| Second run of the same CSV | 6 |

The replay check compares IDs and values as well as counts. A separate failing batch first changes an existing value and then refers to a missing sensor; the entire batch rolls back, including that first correction. The command-line interface is also exercised twice, and repeated `--init` is rejected.

The course conflict policy updates **value only**. It deliberately retains the existing interval and reading ID. Timestamps have no timezone field in this exercise; a real gateway needs an explicit timezone convention before relying on this natural key. Row idempotence does not guarantee idempotent trigger side effects, as Task 3 demonstrates.

Evidence: [ingestion-results.txt](ingestion-results.txt).

## [Task 3 — alarms, audit, and measured cost](triggers.sql)

The baseline [triggers.sql](triggers.sql) raises a vibration alarm on INSERT above 2.0 mm/s and writes an audit row on UPDATE OF value. The test inserts a 2.7 reading and updates it to 1.4: the alarm retains the original 2.7 event, and the audit records old value 2.7 and new value 1.4 with a UTC timestamp. A reading equal to 2.0 and a temperature reading above 2.0 do not raise vibration alarms.

### What the baseline misses

- A correction that crosses above the threshold follows the UPSERT UPDATE path, so the INSERT-only alarm does not run.
- Setting a value to itself still fires UPDATE OF value and adds an audit entry.
- An ordinary UPDATE can edit the audit table; automatic logging alone does not make it immutable.

The optional [hardening.sql](hardening.sql) adds an UPDATE threshold-crossing alarm, logs only actual value changes, and rejects ordinary UPDATE and DELETE operations on audit rows. A double CSV replay in the hardened database leaves six readings, one alarm, and no no-op audit entries. Transaction tests show that readings and trigger side effects roll back together.

These are application-integrity guards, not a tamper-proof audit system: a writer with unrestricted SQL can alter the schema or insert forged audit records. They also do not address every SQL conflict form such as REPLACE. The audit covers value updates, not reading deletion, sensor metadata changes, or interval changes. A historical audit row intentionally has no foreign key to a reading that may later be removed.

### Trigger cost

The benchmark times 10,000 inserts with and without the alarm trigger, using five measured batches per condition. Half the readings exceed the threshold, producing 5,000 alarm inserts in the enabled case. Median times were **23.917 ms without** and **37.171 ms with** the trigger: **55.4% more elapsed time** in this run.

The comparison includes the lookup, threshold test, and extra alarm writes, not just dispatching a trigger. The same schema, unique index, input, transaction size, and durability settings are used in both conditions.

Evidence: [Alarm/audit rows and hardening checks](trigger-results.txt) · [Benchmark method and medians](trigger-cost.md) · [Every sample](trigger-cost.json).

## [Task 4 — access control without a server](access-control.md)

The [machine_health view](health.sql) is created while the database is writable. It returns two rows: temperature peak 42.0 with three readings, and vibration peak 2.7 with three readings.

The executed Windows test sets the read-only file attribute through Python's `os.chmod`, attempts a write, and restores the original setting in a `finally` block. A separate `mode=ro` test is run after restoring file write access, proving that the connection itself rejects DELETE. `PRAGMA query_only` is tested independently too. Each write fails with `attempt to write a readonly database`.

[Access commands and PostgreSQL comparison](access-control.md) explain the Windows adaptation, show the course's Unix commands, and distinguish view output from real authorization. The test confirms that a reader with access to the SQLite file can still query its base tables.

Evidence: [access-results.txt](access-results.txt).

## [Task 5 — BEFORE versus AFTER (stretcher)](timing-variant-results.txt)

The same valid high-vibration insert creates one alarm with either trigger timing. A separate probe sees **zero** matching reading rows during BEFORE and **one** during AFTER. The experiment supplies an explicit reading ID so it does not depend on the undefined automatic rowid before insertion.

Both timings leave no extra alarm or probe rows after an invalid insert. Both can also reject a statement using `RAISE(ABORT, ...)`. AFTER is the clearer default for a derived event because the inserted row exists when the trigger runs; it is still part of the same transaction and is not evidence that the transaction has committed.

Evidence: [timing-variant-results.txt](timing-variant-results.txt) · [Executable experiments](verify.py).

## Evidence and reflection

[verification.json](verification.json) records the environment, passing check counts, and source hashes. [Integrity notes](integrity-notes.md) collect the remaining modeling questions. [Reflection 4](../Reflections/ref04.md) explains the main lessons and questions for the next pod discussion.
