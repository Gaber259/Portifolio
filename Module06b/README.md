# Module 6b — Polyglot Persistence and the Decision

This follows the [Module 6b studio](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/06b-polyglot-persistence.md). Each task is implemented and published separately. The shared-class credentials and an instructor-led outage are unavailable in this workspace, so Task 1 uses the assignment's SQLite fallback; it does not claim a PostgreSQL experiment.

| Work | Status | Evidence |
| --- | --- | --- |
| Task 1 — boundary | Complete using local fallback | [Script](concurrency.py) · [Results](concurrency-results.json) |
| Task 2 — shape | Complete; publication authorized | [Script](json_bench.py) · [Plans](json-output.txt) · [13 checks](json-results.json) |
| Homework — key-value benchmark | Pending | |
| Task 3 — decision | Pending | |
| Homework — project ticket and reflection | Pending | |

## Task 1 — two writers and the boundary

Run `python -X utf8 Module06b/concurrency.py`. The script uses two independent SQLite connections to a temporary on-disk database and replaces only its JSON result file. It does not modify existing portfolio databases.

Connection A begins an IMMEDIATE transaction and increments the counter. Connection B still reads the committed value zero, then its attempted write waits for the configured 100 ms timeout and fails with `database is locked`. After A commits, B retries its atomic increment and the counter becomes two. A rollback leaves the prior committed value intact, and a normal close/reopen preserves it. This tests isolation and persistence across a normal reopen, not power-loss recovery. [SQLite isolation](https://www.sqlite.org/isolation.html).

A separate application-level race has both connections read zero outside a transaction and then each write the previously calculated value one. The final counter is one, even though both writes succeed. Replacing that stale read-modify-write with `SET parts_produced = parts_produced + 1` produces two. Serializing writes does not repair stale decisions made earlier in application code.

Three observations:

1. **Easier:** both local connections use one committed state, so they do not have to reconcile two separate files. A shared server can extend central access to network clients, but that benefit was not measured here.
2. **Harder:** overlapping writers need transaction boundaries, bounded waiting, and a retry or error policy. The second local writer did not proceed while the first held its transaction.
3. **Added remote failure mode:** a server-process failure or network outage can prevent all remote clients from reaching the database even while their applications remain running. That is a reasoned difference, not an outage observed in this fallback. Local files can still fail through local storage or process problems.

The SQL counter update is portable, but connection setup and DDL are not identical: PostgreSQL does not accept SQLite STRICT/PRAGMA, and an INTEGER PRIMARY KEY alone is not an auto-increment declaration there. No shared-server tables or credentials were changed.

## Task 2 — JSON and the session-state choice

Run `python -X utf8 Module06b/json_bench.py`. It builds a disposable in-memory fixture with 1,000 devices and writes the two result files. Both vendor queries return exactly the 334 Fanuc names expected from the Python source objects. `json_extract(meta, '$.vendor')` uses `ix_device_vendor`; `meta ->> 'vendor'` scans the table. The index is attached to the expression used when it was created, so the different shorthand expression does not match it even though these queries return the same values. [SQLite expression indexes](https://www.sqlite.org/expridx.html).

The examples also extract firmware scalars, turn the first object's fields into rows with json_each, and add a calibration field without ALTER TABLE. An indexed vendor change updates the matching result correctly. The tests reject malformed JSON and SQL NULL, but demonstrate that valid JSON scalar `42` still passes the baseline constraint. Missing calibration returns SQL NULL. If the application requires an object, specific keys, or text-valued vendor names, those rules need additional checks and ingestion validation; json_valid only promises valid JSON syntax. [SQLite JSON functions](https://www.sqlite.org/json1.html).

**Shape choice:** use relational columns for stable keys, sites, and relationships; keep evolving vendor attributes in a validated JSON column next to the machine. Document expected keys and index only frequently queried expressions. Session state is different: its main access is one key to one value. A key-value interface is sufficient for that access pattern, but SQLite can implement it with a primary-key table while retaining transactions and SQL. The homework benchmark will compare that choice with shelve before the final decision record.

The gain from JSON is flexible optional fields without a table migration. The cost is explicit validation of shape and value types, expression-specific indexes, and more care when querying or joining extracted values. A key-value store offers simple keyed access but does not itself provide relational joins or SQL-wide queries. No separate document service was installed.
