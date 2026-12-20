# HSBI Databases Portfolio

**Mahmoud Gaber** · [Gaber259 on GitHub](https://github.com/Gaber259)

This portfolio documents my work for the HSBI Databases course, including module notes, SQL and Python scripts, query results, and reflections.

My focus is to understand how databases work and how SQL can be used in practical, real-life applications.

[Current progress and next steps](PROGRESS.md) · [Final project — The 250th Housing](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project) · **[Open the interactive presentation](https://rheinwerk-dbs-team.github.io/rheinwerk-final-project/)** · [Team portfolios](#task-pod-and-teammates)

## Modules

| Module | Focus | Notes and evidence | Reflection |
| --- | --- | --- | --- |
| 1 | Local-first databases, tool setup, and SQL practice | [Module 1](Module01/README.md) | [Reflection 1](Module01/README.md#reflection-1) |
| 2 | Database modeling, integrity, data contracts, and inheritance | [Module 2](Module02/READ%20ME.md) | [Reflection 2](Module02/READ%20ME.md#reflection-2) |
| 3 | LLM-assisted SQL, query plans, index benchmarks, and parameter binding | [Module 3](Module03/README.md) · [Report](Module03/report.md) | [Reflection 3](Reflections/ref03.md) |
| 4 | Data integrity, constraints, replay-safe ingestion, triggers, and access control | [Module 4](Module04/README.md) · [Report](Module04/report.md) | [Reflection 4](Reflections/ref04.md) |
| 5 | Functional dependencies, normalization, reporting caches, and measured trade-offs | [Module 5](Module05/README.md) · [Report](Module05/report.md) | [Reflection 5](Reflections/ref05.md) |
| 6a | Analytical reporting with DuckDB — core Tasks 1–7 complete | [Module 6a](Module06a/README.md) · [Decision memo](Module06a/memo.md) | [Reflection 6a](Reflections/ref06a.md) |
| 6b | JSON, key-value access, concurrency, and storage decisions — technical work complete; live pod defence pending | [Module 6b](Module06b/README.md) · [Decision](Module06b/decision.md) | [Reflection 6b](Reflections/ref06b.md) |
| 7 | RheinWerk Components — The 250th Housing | [Final project](FinalProject/README.md) · [Team repository](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project) | [Team and roles](FinalProject/docs/team.md) |

## Task pod and teammates

My original pod included Lyon Tadeo and Mahmoud Hussein. Our [final project team](FinalProject/docs/team.md) has six members. Select a name for their GitHub profile or a module number for their project assignment.

| Team member | Database portfolio | Module | Responsibility |
| --- | --- | --- | --- |
| [Mohamed Nassar](https://github.com/nassarrrrr) | [Portfolio](https://github.com/nassarrrrr/M.Nassar-HSBI-Database-Portofolio) | [1](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/issues/3) | Pilot generation and SQLite import |
| [Lyon Tadeo](https://github.com/LyonTadz) | [Portfolio](https://github.com/LyonTadz/databases-portfolio) | [2](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/issues/4) | Quality checks and traceability |
| [Mohamed Hamed](https://github.com/mbahnasy426) | [Portfolio](https://github.com/mbahnasy426/Mohamed-Hamed) | [3](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/issues/5) | Recheck priority and machining queues |
| [Mahmoud Gaber](https://github.com/Gaber259) | [Portfolio](https://github.com/Gaber259/Portifolio) | [4](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/issues/6) | Project owner, dispatch rules and rollback |
| [Adam Salman](https://github.com/adamhsalman-droid) | [Portfolio](https://github.com/adamhsalman-droid/Adam.Salman-Portfolio) | [5](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/issues/7) | Normalization and station reporting |
| [Mahmoud Hussein](https://github.com/mahmoudhussein21) | [Portfolio](https://github.com/mahmoudhussein21/databases-portfolio) | [6a](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/issues/8) · [6b](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/issues/9) | DuckDB, Parquet and capacity trials |

## Practical evidence

### Module 1

| Task | Evidence |
| --- | --- |
| [4 — SQLite shell tour](module-01/shell-tour.txt) | [Results and timing](module-01/shell-tour.txt) · [SQL export](module-01/tour.sql) |
| [5 — SQL Island](Module01/sql-island.md) | [Certificate and written-answer page](Module01/sql-island.md) |
| [6 — Telemetry](module-01/task6-evidence.md) | [Queries, results, timings, and database details](module-01/task6-evidence.md) |
| [7 — AI-query verification](module-01/task7-verification.md) | [Prompt, SQL, query plans, and verification checks](module-01/task7-verification.md) |

Task 5's personal written answers and Task 7's personal verification paragraph still need to be added.

### Module 2

| Task | Evidence |
| --- | --- |
| [1 — ER model](Module02/er-audit.md) | [Diagram, entities, keys, and relationships](Module02/er-audit.md) |
| [2 — Integrity defects](Module02/integrity-audit.md) | [Executed queries, results, and production impacts](Module02/integrity-audit.md) |
| [3 — Data contract](Module02/contract.py) | [Pydantic and SQLAlchemy code](Module02/contract.py) |
| [4 — Inheritance](Module02/inheritance.md) | [Schema alternatives, tests, and decision](Module02/inheritance.md) |

Task 1's dedicated cardinality-count evidence remains to be added. See the module page for further notes and task status.

### Module 3

| Task | Evidence |
| --- | --- |
| [Setup and Task 1 — generate and verify SQL](Module03/queries.sql) | [Setup, prompt, predictions, and results](Module03/README.md) |
| [Task 2 — index benchmark](Module03/benchmark-results.md) | [Measured medians and verification](Module03/benchmark-results.md) · [Raw plans](Module03/query-plans.txt) |
| [Task 3 — SQL injection](Module03/injection_demo.py) | [Executable demo](Module03/injection_demo.py) · [Actual output](Module03/injection-output.txt) |
| [Task 4 — relational algebra](Module03/algebra.md) | [Expression and SQL comparison](Module03/algebra.md) |
| [Task 5 — optional rewrites](Module03/queries.sql) | [Correlated and window queries](Module03/queries.sql) · [Comparison](Module03/README.md#task-5--late-order-rewrites-stretcher) |
| [Pod-study technical work](Module03/sql-notes.md) | [SQL notes and safari](Module03/sql-notes.md) |

The Module 3 queries and checks were executed on Python 3.14.8 / SQLite 3.53.1. The reflection summarises the takeaways, and the SQL notes include questions for the next pod exchange.

### Module 4

| Task | Evidence |
| --- | --- |
| [Setup and Task 1 — constraints](Module04/README.md#task-1--prove-the-constraints) | [Schema and exact errors](Module04/README.md#task-1--prove-the-constraints) |
| [Task 2 — replay-safe CSV ingestion](Module04/ingest.py) | [Ingestion script](Module04/ingest.py) · [Double-run proof](Module04/ingestion-results.txt) |
| [Task 3 — alarms, audit, and trigger cost](Module04/trigger-results.txt) | [Trigger evidence](Module04/trigger-results.txt) · [Measured cost](Module04/trigger-cost.md) |
| [Task 4 — access control](Module04/access-control.md) | [Windows demonstration and PostgreSQL comparison](Module04/access-control.md) |
| [Task 5 — optional timing experiment](Module04/timing-variant-results.txt) | [BEFORE/AFTER results](Module04/timing-variant-results.txt) |
| [Pod-study technical work](Module04/integrity-notes.md) | [Integrity notes](Module04/integrity-notes.md) |

The Module 4 checks use disposable databases and preserve existing practice files. The baseline course triggers and optional improvements are tested separately.

### Module 5

| Round | Evidence |
| --- | --- |
| [1–2 — dependencies, diagrams, and anomalies](Module05/normalization-notes.md) | [Normalization notes](Module05/normalization-notes.md) · [ER sketches](Module05/er-sketches.md) |
| [3 — 200,000-row decomposition](Module05/normalize.sql) | [3NF DDL](Module05/normalize.sql) · [Reconstruction checks](Module05/normalization-results.txt) |
| [4–5 — reads, writes, and storage](Module05/benchmark-results.md) | [Measured comparison](Module05/benchmark-results.md) · [Query plans](Module05/query-plans.txt) |
| [6 — decision and report freshness](Module05/recommendation.md) | [Recommendation memo](Module05/recommendation.md) · [Atomic refresh proof](Module05/refresh-results.txt) |
| [7 — harvest and optional experiments](Module05/normalization-notes.md#round-7--curiosities-and-gate-questions) | [Curiosities](Module05/normalization-notes.md#round-7--curiosities-and-gate-questions) · [DuckDB comparison](Module05/benchmark-results.md#optional-duckdb-comparison) |

The comparisons use matching results, repeated warm measurements, and separate table/index storage figures. The full reflection is linked above; existing practice databases are not modified by the verification scripts.

## Final project

[Shared project repository](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project) · **[Open the interactive presentation](https://rheinwerk-dbs-team.github.io/rheinwerk-final-project/)** · [PDF preview](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/blob/main/presentation/fair/The%20250th%20Housing.pdf) · [Project story](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/blob/main/docs/STORYLINE.md)

In **The 250th Housing**, our team used simulated production records to decide which 250 housings could ship and how to produce 350 more. My role as project owner covered dispatch integrity. The [SQLite release trigger](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/blob/main/presentation/fair/source/dispatch.sql) blocked a failed housing, and the application rolled back the attempted swap.

[Portfolio planning documents](FinalProject/README.md) include the [charter](FinalProject/charter.md), [requirements](FinalProject/docs/requirements.md), [backlog](FinalProject/docs/backlog.md), and [team notes](FinalProject/docs/team.md).

## Additional notes

- [Module 1 screenshots and certificate](Module01/pictures/README.md)
- [Course reflection prompts](Reflections/README.md)
- [Hardware notes](Hardware/README.md)
