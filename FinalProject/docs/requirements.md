# Production Line Bottleneck Tracker — requirements plan

> Original planning document. See the [six-member team and portfolios](team.md) and the [shared RheinWerk project](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project) for the final assignments and implementation.

**Draft: 26 November 2026.** The project uses explicitly synthetic production records inspired by an internship problem. The current pod is Mahmoud Gaber (`Gaber259`), `LyonTadz`, and `mahmoudhussein21`; the merging pod is undecided. Owners below are proposed assignments, not agreed commitments. Dates are proposed internal targets in Europe/Berlin, not an official submission deadline.

| ID | Course must-have and planned evidence | Proposed owner | Target |
| --- | --- | --- | --- |
| R1 | **Embedded schema:** one SQLite file; documented station, part, shift, operation, downtime, scenario, and action relationships; enforced foreign keys. Evidence: `schema.sql`, `docs/schema.md`, invalid-reference test. | LyonTadz | 30 Nov 2026 |
| R2 | **Reproducible ingestion:** seeded generator creates labelled synthetic CSV logs; loader uses stable keys and a transaction; a second import preserves row counts and contents. Evidence: `generate.py`, `ingest.py`, generation manifest, replay test. Synthetic-only acceptance remains open; see below. | Gaber259 | 1 Dec 2026 |
| R3 | **Measured index:** compare a station/shift query with and without a candidate index on at least 100,000 operation records. Preserve equal results, before/after plans, five alternating measured runs after warm-up, and medians. Evidence: `docs/benchmarks/`. | LyonTadz | 7 Dec 2026 |
| R4 | **Safe inputs:** bind every external SQL value; allowlist any selectable SQL identifiers. An isolated injection demonstration shows unsafe versus parameterized behavior. Evidence: security test and `docs/security.md`. | mahmoudhussein21 | 3 Dec 2026 |
| R5 | **Integrity and automation:** enforce arrival ≤ start < finish when the timestamps are present, preserve waiting/in-progress states, validate references and action states, and audit action changes with a trigger. Evidence: accepted/rejected writes and audit records. | LyonTadz | 3 Dec 2026 |
| R6 | **Evaluation:** record data size, load time, query timings, integrity results, and baseline/intervention output and waiting. Fix demand, observation window, and random inputs for paired scenarios; explain simulation limits. Evidence: `docs/evaluation.md`. | Gaber259 | 8 Dec 2026 |
| R7 | **Reliability and interface:** CLI shows station waiting/output and lets a supervisor assign and update an action. Invalid rows roll back the import; missing records produce a clear message; corrected input can be retried. Evidence: live slice and failure/recovery tests. | mahmoudhussein21 | 4 Dec 2026 |

**Delivery targets:** first end-to-end slice on 2 December; evidence complete on 8 December; rebuild instructions and report on 9 December; rehearsal and fallback recording on 11 December. Revise these after the demo date and merged team are known.

**Data-source question:** the [catalogue](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-project-catalogue.md) explicitly includes generated logs, while the [syllabus](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/syllabus.md#final-project-requirements-5-points) says “actual data.” Record the instructor's clarification before treating R2 as satisfied. Generated records will never be presented as AKL observations. No clarification has been received or requested on the team's behalf.

The seven rows are the system criteria, not seven separate grading points. The [studio brief](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-final-project-studio.md) also requires team/contribution records, a backlog, the five-section report, a demo plan, and an evidence-based AI log. These are included in the [backlog](backlog.md); proposed roles are in [team.md](team.md).
