# Module 6b — Polyglot Persistence and the Decision

## Learning Goals

From the [course learning goals](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/06b-polyglot-persistence.md). Task titles below open the corresponding files or evidence sections.

<a id="lg1"></a>
### LG1 — Documents

Store **semi-structured data (JSON)** in SQLite and query it with `json_extract`/`json_each` and an **expression index**.

**Evidence:** [Task 2 — JSON and expression indexes](json_bench.py)

<a id="lg2"></a>
### LG2 — Keyvalue

Implement and evaluate a **key-value access pattern** against SQLite.

**Evidence:** [Homework — Key-value comparison](kv_compare.py) · [Measured results](kv-results.md)

<a id="lg3"></a>
### LG3 — Transactions

Explain **ACID vs. BASE** and the **CAP theorem** in terms of the systems you actually ran.

**Evidence:** [Task 1 — Transaction experiment](concurrency.py) · [Task 3 — ACID, BASE, and CAP notes](README.md#acid-base-and-cap-in-these-experiments)

<a id="lg4"></a>
### LG4 — Decision

Choose an engine per workload and **defend the choice with a measurement**.

**Evidence:** [Task 3 — Storage decision](decision.md) · [Defence preparation](README.md#task-3--decision-and-defence). The live pod defence remains pending.

<a id="lg5"></a>
### LG5 — Server

Say what changes — and what gets harder — when the same data lives on a **server**.

**Evidence:** [Task 1 — Boundary observations and local fallback](README.md#task-1--two-writers-and-the-boundary). The permitted SQLite fallback was executed; a shared-server experiment is not claimed.

This follows the [Module 6b studio](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/06b-polyglot-persistence.md). Each task is implemented and published separately. The shared-class credentials and an instructor-led outage are unavailable in this workspace, so Task 1 uses the assignment's SQLite fallback; it does not claim a PostgreSQL experiment.

| Work | Status | Evidence |
| --- | --- | --- |
| [Task 1 — boundary](concurrency.py) | Complete using local fallback | [Script](concurrency.py) · [Results](concurrency-results.json) |
| [Task 2 — shape](json_bench.py) | Complete; publication authorized | [Script](json_bench.py) · [Plans](json-output.txt) · [13 checks](json-results.json) |
| [Homework — key-value benchmark](kv_compare.py) | Complete; publication authorized | [Script](kv_compare.py) · [Four timings](kv-results.md) · [Samples](kv-results.json) |
| [Task 3 — decision](decision.md) | Record and self-review complete; live pod exchange pending | [Decision](decision.md) · [Defence notes](#task-3--decision-and-defence) |
| [Homework — project ticket](project-ticket.md) | Complete; publication authorized | [Person, problem, first query, and synthetic source](project-ticket.md) |
| [Homework — reflection](../Reflections/ref06b.md) | Complete; publication authorized | [Reflection 6b](../Reflections/ref06b.md) |

## [Task 1 — two writers and the boundary](concurrency.py)

Run `python -X utf8 Module06b/concurrency.py`. The script uses two independent SQLite connections to a temporary on-disk database and replaces only its JSON result file. It does not modify existing portfolio databases.

Connection A begins an IMMEDIATE transaction and increments the counter. Connection B still reads the committed value zero, then its attempted write waits and fails with `database is locked`: the timeout was configured as 100 ms and elapsed time was 163.683 ms in this run. After A commits, B retries its atomic increment and the counter becomes two. A rollback leaves the prior committed value intact, and a normal close/reopen preserves it. This tests isolation and persistence across a normal reopen, not power-loss recovery. [SQLite isolation](https://www.sqlite.org/isolation.html).

A separate application-level race has both connections read zero outside a transaction and then each write the previously calculated value one. The final counter is one, even though both writes succeed. Replacing that stale read-modify-write with `SET parts_produced = parts_produced + 1` produces two. Serializing writes does not repair stale decisions made earlier in application code.

Three observations:

1. **Easier:** both local connections use one committed state, so they do not have to reconcile two separate files. A shared server can extend central access to network clients, but that benefit was not measured here.
2. **Harder:** overlapping writers need transaction boundaries, bounded waiting, and a retry or error policy. The second local writer did not proceed while the first held its transaction.
3. **Added remote failure mode:** a server-process failure or network outage can prevent all remote clients from reaching the database even while their applications remain running. That is a reasoned difference, not an outage observed in this fallback. Local files can still fail through local storage or process problems.

The SQL counter update is portable, but connection setup and DDL are not identical: PostgreSQL does not accept SQLite STRICT/PRAGMA, and an INTEGER PRIMARY KEY alone is not an auto-increment declaration there. No shared-server tables or credentials were changed.

## [Task 2 — JSON and the session-state choice](json_bench.py)

Run `python -X utf8 Module06b/json_bench.py`. It builds a disposable in-memory fixture with 1,000 devices and writes the two result files. Both vendor queries return exactly the 334 Fanuc names expected from the Python source objects. `json_extract(meta, '$.vendor')` uses `ix_device_vendor`; `meta ->> 'vendor'` scans the table. The index is attached to the expression used when it was created, so the different shorthand expression does not match it even though these queries return the same values. [SQLite expression indexes](https://www.sqlite.org/expridx.html).

The examples also extract firmware scalars, turn the first object's fields into rows with json_each, and add a calibration field without ALTER TABLE. An indexed vendor change updates the matching result correctly. The tests reject malformed JSON and SQL NULL, but demonstrate that valid JSON scalar `42` still passes the baseline constraint. Missing calibration returns SQL NULL. If the application requires an object, specific keys, or text-valued vendor names, those rules need additional checks and ingestion validation; json_valid only promises valid JSON syntax. [SQLite JSON functions](https://www.sqlite.org/json1.html).

**Shape choice:** use relational columns for stable keys, sites, and relationships; keep evolving vendor attributes in a validated JSON column next to the machine. Document expected keys and index only frequently queried expressions. Session state is different: its main access is one key to one value. A key-value interface is sufficient for that access pattern, but SQLite can implement it with a primary-key table while retaining transactions and SQL. The homework benchmark will compare that choice with shelve before the final decision record.

The gain from JSON is flexible optional fields without a table migration. The cost is explicit validation of shape and value types, expression-specific indexes, and more care when querying or joining extracted values. A key-value store offers simple keyed access but does not itself provide relational joins or SQL-wide queries. No separate document service was installed.

## [Homework — key-value benchmark and choice](kv_compare.py)

Run `python -X utf8 Module06b/kv_compare.py`. It uses fresh temporary on-disk files, a full warm-up, and three measured runs with alternating store order. All 20,000 values are verified during reads and again after normal close/reopen, together with counts and missing keys. Its only retained outputs are the Markdown and JSON evidence. `Module06b/sessions*` is ignored as required by the assignment, even though these tests use temporary directories.

| Path | Set 20,000 values | Get 20,000 values |
| --- | ---: | ---: |
| shelve, dbm.sqlite3 backend | about 36 seconds | about 0.2 seconds |
| Direct SQLite, one write transaction | about 0.1 seconds | about 2 seconds |

The exact medians and ranges are in [the results](kv-results.md). SQLite was faster for the batched writes; shelve was faster for these warm keyed reads. This is not a comparison of independent storage engines: the actual shelf backend is dbm.sqlite3. The inspected Python implementation opens its SQLite connection with autocommit and attempts WAL mode, while our direct SQLite path inserts all rows in one transaction using its default DELETE journal and FULL synchronous setting. API calls, pickling, transaction scope, and cache behaviour also differ. The measurements evaluate the course's two application paths, not matched durability guarantees or a universal engine ranking. [Python shelve documentation](https://docs.python.org/3.14/library/shelve.html).

I would ship the SQLite session table for this local dashboard: it keeps transactions and queries in the existing operational store, and the measured read cost does not establish a need for a second access layer. The accepted trade-off is slower measured keyed reads than shelve in this run. A read-heavy workload with a strict latency target should be tested separately before settling the choice. Session expiry and authentication are not implemented by this benchmark.

SQLite can filter, join, and aggregate across sessions in SQL; shelve offers a dictionary API and requires application iteration for that analysis. The current fixture stores only strings and has no event timestamp, so a question such as 'which city filters were used last week?' would additionally require timestamped history and structured filter fields. A fast lookup alone cannot answer data that was never recorded.

## [Task 3 — decision and defence](decision.md)

The [one-page decision record](decision.md) fills all four required workloads with actual course evidence. The report row uses our measurements, not the course's example 100x ratio. The session row already uses the completed homework, not reference figures.

Prepared self-review answers for the pod defence:

- **Which row has no measurement?** Every required row cites a measurement or executed observation. Crash durability, live shared-server access, and scheduled refresh are not tested deployments and are labelled accordingly.
- **Where is data duplicated, and who updates it?** Parquet duplicates historical SQLite data. The proposed reporting maintainer owns an after-shift snapshot and validation; the application must display its age. The owner role and schedule are proposals.
- **What if two people write at once?** The fallback's second writer received SQLITE_BUSY. Short transactions and bounded retry handle contention; atomic increments avoid the demonstrated stale-read overwrite. Server transactions also require correct application logic; no PostgreSQL result is claimed.
- **Why a database rather than spreadsheets?** The demonstrated constraints reject invalid input, transactions roll back a failed batch, replay keys prevent duplicate readings, and indexed queries preserve relationships and retrieve shared state. Independent copied spreadsheets do not provide this implemented transaction and constraint behaviour.

**Recorded refinement after measurement:** the session choice is now a SQLite table, rather than choosing shelve simply because the access pattern is key-value. The write/read timings and the discovery that shelve itself uses SQLite here justify keeping the existing operational store while explicitly accepting slower measured reads. This is a technical self-review change, not feedback attributed to another pod.

**Live defence still pending:** exchange the record with a neighbouring pod, record their actual question, and note the agreed change or the reason for retaining the choice. No meeting, presentation, or peer response is invented. The written record and preparation are complete.

## ACID, BASE, and CAP in these experiments

ACID means atomicity, consistency, isolation, and durability. The rollback test demonstrates all-or-nothing work; constraints enforce declared consistency rules; separate connections do not see the uncommitted increment. Normal reopen confirms stored data but is not a power-loss test. SQLite's journaling supports crash recovery under its documented filesystem and durability assumptions; being local alone does not make an arbitrary store ACID. [SQLite atomic commit](https://www.sqlite.org/atomiccommit.html).

BASE means basically available, soft state, and eventual consistency: a distributed design can accept temporarily differing copies under an explicit convergence model. None of the local tests implemented such a distributed service. A periodically refreshed report can be stale, but that alone does not demonstrate a BASE system.

CAP concerns a distributed read/write system during a network partition: it cannot guarantee both linearizable consistency and availability for every request at non-failing nodes. It is not simply 'pick any two' during normal operation. Our two-connection file lock is local contention, not a network partition, and a refused write is not evidence that SQLite has been classified as a distributed CP system. [Gilbert and Lynch's CAP proof](https://www.comp.nus.edu.sg/~gilbert/pubs/BrewersConjecture-SigAct.pdf).

## [Homework — project ticket](project-ticket.md)

[The one-paragraph ticket](project-ticket.md) uses the existing production-line idea: a supervisor deciding which station to investigate, a first shift/station query, and reproducible synthetic inputs because no company records are available. It proposes seed 42 without claiming that the generator or application already exists. The ticket does not change the final project's agreed status or assign teammates new work.

## Completion and remaining classroom work

The local fallback, JSON experiment, key-value homework, decision record, project ticket, and [reflection](../Reflections/ref06b.md) are complete. [The final evidence audit](verification.json) checks recorded results, source syntax, artifact hashes, and local document links. Practical scripts use disposable stores; generated database files are not committed. All scripts replace their named evidence files when rerun, so review the explanatory numbers if a new run changes them.

The actual pod exchange and its feedback remain to be recorded by the participants. The shared PostgreSQL exercise was replaced by the permitted local fallback; no server outage, peer discussion, crash-recovery test, or deployed project is claimed. This is completion of the reproducible technical work and written preparation, not a record of classroom attendance.
