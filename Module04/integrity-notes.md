# Module 4 — integrity notes

## References

- [Course Module 4](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/04-integrity-constraints-and-triggers.md).
- [SQLite foreign keys](https://www.sqlite.org/foreignkeys.html), [STRICT tables](https://www.sqlite.org/stricttables.html), and [generated columns](https://www.sqlite.org/gencol.html).
- [SQLite triggers](https://www.sqlite.org/lang_createtrigger.html) and [UPSERT](https://www.sqlite.org/lang_upsert.html).
- [Executed acceptance test](acceptance-results.txt), [constraint tests](constraint-results.txt), and [trigger experiments](trigger-results.txt).

## Integrity has layers

| Layer | Rule in this module | Concrete failure |
| --- | --- | --- |
| Entity | Primary key, required fields, unique machine/metric pair | Two sensors cannot occupy the same machine/metric slot. |
| Referential | Reading references sensor | Sensor 99 is rejected when enforcement is enabled. |
| Domain | Allowed metric, sensible range, positive interval, STRICT type | `hot`, 9000, and interval 0 are rejected. |

The initial table has none of these guards. SQLite's ordinary type affinity does not prevent text from entering a REAL-affinity column. In the acceptance test, every junk row is stored without an error.

## Questions checked by execution

**Does STRICT reject everything written in quotes?** No. The string `'41.5'` converts to a REAL and is accepted, while `'hot'` cannot convert and is rejected. STRICT constrains the stored type; it does not prove that a sensor is accurate. [STRICT tables](https://www.sqlite.org/stricttables.html).

**Does CHECK reject NULL?** A CHECK whose result is NULL does not fail. The separate scratch table accepts NULL under `CHECK(value > 0)`. A required value also needs NOT NULL, which the reading schema includes. [Acceptance evidence](acceptance-results.txt).

**Does a NULL INTEGER PRIMARY KEY fail?** In this example it allocates an ID. The actual entity checks are uniqueness and the stored non-null identity, not rejection of an omitted auto-generated ID. The duplicate explicit ID test fails.

**Can CHECK guarantee that a sensor exists?** A row-level range check cannot enforce this cross-table relationship; use a foreign key. The alarm's rule also needs another table's metric, so it uses a trigger with a sensor lookup.

**Why enable foreign keys on every connection?** The switch belongs to the connection, not the database file. The experiment turns it off, inserts an orphan, turns it back on, and finds the old violation with `PRAGMA foreign_key_check`. Re-enabling enforcement does not repair existing data; the ingest function enables and checks the setting before starting its transaction. [Foreign-key documentation](https://www.sqlite.org/foreignkeys.html).

**What does a generated column guarantee?** The stored inputs determine the derived result, and a writer cannot assign the derived field directly. The course uses a VIRTUAL column, which is computed on reading; a STORED column is computed on writing and uses storage. Neither choice guarantees correct units or correct input measurements. [Generated columns](https://www.sqlite.org/gencol.html).

**What does UPSERT guarantee?** The unique index identifies a replay of the same sensor and timestamp. The conflict handler updates the existing value instead of adding another reading. It does not suppress UPDATE triggers, fix invalid foreign keys, or automatically update columns omitted from its SET list. [UPSERT documentation](https://www.sqlite.org/lang_upsert.html).

**Which trigger timing can reject a statement?** Both BEFORE and AFTER can call `RAISE(ABORT, ...)`. AFTER does not mean “after commit.” In the timing experiment the reading is visible to an AFTER probe but not to a BEFORE probe, and a failed statement leaves no new reading or trigger rows. [Timing evidence](timing-variant-results.txt).

## Remaining limits of the model

- The shared value range allows a negative vibration reading and a plausible but incorrect temperature. Metric-specific limits and sensor-quality checks would be needed for a deployed system.
- The SQL timestamp column is only TEXT. The CSV parser checks format and calendar validity, but a direct SQL writer can still store `not-a-date`. A timezone convention is also needed.
- The unit is required but not checked against the metric. Naming a product of temperature and time `energy_j` does not make it joules.
- The baseline alarm covers INSERT, not UPDATE. The optional update trigger records upward crossings, rather than an event on every above-threshold correction.
- The audit records value updates. Guard triggers block normal edits and deletions, but unrestricted database writers remain trusted.
- The health view reports the peak over all stored readings, not necessarily the latest machine condition. A machine with no readings is absent because the view uses an inner join.

## Curiosities for the next pod exchange

The most useful comparisons are CHECK with NULL, numeric-text conversion in STRICT tables, and replaying a reading without changing its value. Another question is whether an alarm should represent a historical event or a current active condition; that choice changes how lowering a reading should behave. The benchmark provides a concrete example for discussing how much extra work belongs in an ingestion trigger.

For the next discussion, compare exact error messages and SQLite versions, then choose one remaining modeling rule to test.
