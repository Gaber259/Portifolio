# Module 4 Report: Data Integrity, Constraints and Edge Triggers

**Mahmoud Gaber · HSBI Databases Portfolio · 11 November 2026**

## Introduction

Module 4 focused on enforcing data rules inside an embedded database. The scenario used a local gateway recording machine telemetry in SQLite. In this setting, important rules should not depend entirely on an application remembering to validate every write.

The work covered entity, referential, and domain integrity, generated columns, replay-safe ingestion, automatic alarms, audit records, and read-only access. The experiments ran on Python 3.14.8 and SQLite 3.53.1. The verification suite completed 72 checks successfully, with the original course triggers and optional improvements tested separately. [Verification record](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module04/verification.json).

## Constraints and data quality

The first experiment compared a permissive table with a constrained version. The permissive table accepted invalid values without complaint, including a temperature of 9000, the text `hot`, an unsupported metric, and missing fields. The constrained schema used primary keys, required fields, uniqueness rules, foreign keys, CHECK constraints, and STRICT typing.

| Test | Observed outcome |
| --- | --- |
| Reading value 9000 | Rejected by the value-range CHECK |
| Text `hot` in the REAL value column | Rejected by STRICT typing |
| Reading referencing sensor 99 | Rejected by the foreign key |
| Duplicate machine-and-metric sensor | Rejected by UNIQUE |
| Missing reading value | Rejected by NOT NULL |
| Interval of zero | Rejected by the positive-interval CHECK |

Two findings required careful interpretation. A CHECK alone can accept NULL, so a required value also needs NOT NULL. STRICT can accept a numeric string if SQLite can convert it to the declared type without loss; it does not reject every quoted number.

Foreign-key enforcement was enabled and checked on each ingestion connection. A separate experiment showed that turning enforcement back on does not repair an orphan row inserted while it was disabled. [Exact statements and errors](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module04/constraint-results.txt).

## Generated values and replay-safe ingestion

The generated column calculated `value × interval_s`. For a value of 41.5 and an interval of one second, the result was 41.5, and direct assignment to the generated column was rejected. However, the course name `energy_j` is misleading for temperature and vibration measurements: multiplying temperature by time does not produce joules. The experiment therefore verifies consistent calculation, not correct physical units for every metric.

The ingestion task used a unique key on `(sensor_id, ts)` and an UPSERT statement. A repeated reading updated the existing value instead of inserting a duplicate. Running the six-row CSV twice left exactly six readings, with unchanged identities and values on the second run.

The Python ingestion function used bound parameters and one transaction per file. When a test batch first corrected a valid reading and then referenced a missing sensor, the whole batch rolled back. The course UPSERT policy changes only the value; an existing interval is retained. [Ingestion and rollback evidence](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module04/ingestion-results.txt).

## Alarm and audit triggers

The baseline alarm trigger recorded vibration readings above 2.0 mm/s on INSERT. A 2.7 reading produced an alarm, and changing it to 1.4 produced an audit record containing the old and new values.

Further tests exposed three limitations. An INSERT-only alarm missed a threshold crossing caused by an UPSERT UPDATE. An unchanged replay still added an audit entry because UPDATE OF value fires even when the value remains the same. The audit table also allowed ordinary edits, so automatic logging alone did not make it immutable.

The optional improvements added an UPDATE threshold-crossing alarm, restricted auditing to actual value changes, and blocked ordinary updates and deletions of audit rows. These guards improve application integrity, but they are not tamper-proof protection against a writer with unrestricted SQL access. [Trigger results and improvements](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module04/trigger-results.txt).

## Trigger cost and access control

The benchmark inserted 10,000 readings per batch into fresh on-disk databases, with half exceeding the vibration threshold. Five measured batches followed a warm-up for each condition, alternating between conditions. The timer included insertion and commit, and both conditions used the same schema and indexes apart from the alarm trigger.

| Condition | Median elapsed time | Alarm rows |
| --- | ---: | ---: |
| Without alarm trigger | 23.917 ms | 0 |
| With alarm trigger | 37.171 ms | 5,000 |

The enabled case took 55.4% longer. This includes the sensor lookup, threshold evaluation, and 5,000 additional writes, rather than trigger dispatch alone. [Benchmark method and samples](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module04/trigger-cost.md).

The Windows access tests confirmed that the read-only file attribute, a `mode=ro` connection, and `PRAGMA query_only` each blocked writes in the tested conditions. The file attribute did not establish per-user Windows permissions, and a writable connection could turn `query_only` off again. The health view simplified reporting, but did not stop a reader with access to the SQLite file from querying base tables. Unlike a server's role-and-privilege system, file-level access does not distinguish tenants sharing the same application account. [Access-control evidence](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module04/access-control.md).

## Conclusion

The optional BEFORE/AFTER experiment confirmed that AFTER means after the row operation, not after transaction commit. Both trigger timings can reject a statement, and failed operations leave no new trigger effects behind.

The main lesson is that integrity requires several layers. Constraints reject invalid stored values and relationships, transactions keep related changes together, triggers maintain derived records, and access controls limit writers. Each mechanism must be tested against the exact rule it is intended to enforce.
