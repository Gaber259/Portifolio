# RheinWerk Components — The 250th Housing

[Shared project repository](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project) · [Interactive presentation](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/tree/main/presentation/fair) · [PDF preview](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/blob/main/presentation/fair/The%20250th%20Housing.pdf) · [Project story](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/blob/main/docs/STORYLINE.md) · [Team portfolios](docs/team.md)

## Learning Goals

From the [course learning goals](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-final-project-studio.md). Task titles below open the corresponding files or evidence sections.

The shared repository contains the working pilot and the final nine-screen demonstration. The local planning documents preserve the original project proposal.

<a id="lg1"></a>
### LG1 — Story

Turn a named person's problem into a schema, a first query, and an interface.

**Evidence:** [Task 1 — Find the story](charter.md) · [Task 3 — Explore the working pilot](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/tree/main/presentation/fair)

<a id="lg2"></a>
### LG2 — Pipeline

Build a reproducible, idempotent ingestion pipeline.

**Evidence:** [Task 2 — Map ingestion evidence](docs/requirements.md) · [Task 3 — Generator and replay-safe loader](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/blob/main/pilot/pilot.py)

<a id="lg3"></a>
### LG3 — Performance

Prove one performance decision with `EXPLAIN QUERY PLAN` and a timing.

**Evidence:** [Task 4 — Index and timing proof](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/blob/main/evidence/part-3/benchmark.txt)

<a id="lg4"></a>
### LG4 — Integrity

Enforce one domain rule in the database and secure every external input.

**Evidence:** [Module 4 — Integrity and sign-off](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/tree/main/Module04) · [Task 4 — Dispatch rules](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/blob/main/presentation/fair/source/dispatch.sql) · [Parameterized lookup](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/blob/main/presentation/fair/source/database.js)

<a id="lg5"></a>
### LG5 — Defence

Demo the system live and defend the part you own.

**Evidence:** [Task 5 — Presenter playbook](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/blob/main/docs/PRESENTATION-PLAYBOOK.md) · [Planning history](docs/progress.md)

The project is inspired by an internship bottleneck and uses clearly labelled synthetic data. The first pilot shift can now be generated, loaded into SQLite, and reported from the command line.

**Original proposal** · [Two-page team pitch (PDF)](team-pitch.pdf) · [Editable pitch](team-pitch.md) · [Progress and decisions](docs/progress.md).

The current story follows a new customer contract introduced on an existing production line. The fictional target is 600 accepted housings in 450 planned production minutes. The team compared station queues, processing times, downtime and quality before simulating a change to the setup process.

| Studio step | Review material | Status |
| --- | --- | --- |
| [1 — Find the story](charter.md) | [Charter](charter.md) · [Story and data types](docs/story-and-data.md) | New-contract story and proposed data design prepared. |
| [2 — Map the evidence](docs/requirements.md) | [Requirements](docs/requirements.md) · [Backlog](docs/backlog.md) · [Team](docs/team.md) | Draft plan prepared with proposed owners and dates. |
| [3 — Build the vertical slice](pilot/README.md) | [Pilot demo and product-testing trace](pilot/README.md) | A synthetic shift, SQLite load, station report, product tests, and an action log are working. |

## Original module outline

The original 14-slide outline grouped the work into seven parts. The [final presentation](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/tree/main/presentation/fair) uses nine screens and two presenters. See the [six members and their portfolios](docs/team.md).

| Part | Course module | What the presenter shows |
| --- | --- | --- |
| 1 | Module 1 | The new contract, a generated baseline shift, and the first SQLite report. |
| 2 | Module 2 | A part ID connecting the design revision, measurements, and production history. |
| 3 | Module 3 | The machining queue in the shift report, plus the measured effect of a database index. |
| 4 | Module 4 | A safe import replay, a rejected batch, and the audit history for an improvement action. |
| 5 | Module 5 | Compare querying the normalized tables with reading and refreshing a flat reporting copy. |
| 6 | Module 6a | Check whether DuckDB and Parquet help with reporting across many shifts. |
| 7 | Module 6b | Explain where the data should live, then present the baseline and intervention results and the recommended production change. |

The simulated first pickup cleared 250 housings. The [capacity results](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project/blob/main/presentation/fair/evidence/capacity.csv) support testing a 15-second setup transfer before committing to the second pickup.
