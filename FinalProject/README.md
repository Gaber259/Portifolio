# Production Line Bottleneck Tracker

## Learning Goals

From the [course learning goals](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-final-project-studio.md). Task titles below open the corresponding files or evidence sections.

The project is at the planning stage; links to unimplemented work are labelled as planned.

<a id="lg1"></a>
### LG1 — Story

Turn a named person's problem into a schema, a first query, and an interface.

**Evidence:** [Task 1 — Find the story](charter.md) · [Task 3 — Build the vertical slice (planned)](docs/backlog.md). The story and data design are drafted; implementation is pending.

<a id="lg2"></a>
### LG2 — Pipeline

Build a reproducible, idempotent ingestion pipeline.

**Evidence:** [Task 2 — Map ingestion evidence](docs/requirements.md) · [Task 3 — Generator and replay-safe loader (planned)](docs/backlog.md)

<a id="lg3"></a>
### LG3 — Performance

Prove one performance decision with `EXPLAIN QUERY PLAN` and a timing.

**Evidence:** [Task 4 — Index and timing proof (planned)](docs/backlog.md)

<a id="lg4"></a>
### LG4 — Integrity

Enforce one domain rule in the database and secure every external input.

**Evidence:** [Task 4 — Integrity and input-safety proof (planned)](docs/requirements.md)

<a id="lg5"></a>
### LG5 — Defence

Demo the system live and defend the part you own.

**Evidence:** [Task 5 — Rehearse and present (planned)](docs/backlog.md) · [Current project progress](docs/progress.md)

The project is inspired by an internship bottleneck and uses clearly labelled synthetic data. The first pilot shift can now be generated, loaded into SQLite, and reported from the command line.

**Start here:** [Two-page team pitch (PDF)](team-pitch.pdf) · [Editable pitch](team-pitch.md) · [Progress and decisions](docs/progress.md).

The current story follows a new customer contract introduced on an existing production line. The fictional target is 600 accepted housings in 450 planned production minutes. The application will compare station waiting, processing, stops, and quality, then track and evaluate a proposed improvement.

| Studio step | Review material | Status |
| --- | --- | --- |
| [1 — Find the story](charter.md) | [Charter](charter.md) · [Story and data types](docs/story-and-data.md) | New-contract story and proposed data design prepared. |
| [2 — Map the evidence](docs/requirements.md) | [Requirements](docs/requirements.md) · [Backlog](docs/backlog.md) · [Team](docs/team.md) | Draft plan prepared with proposed owners and dates. |
| [3 — Build the vertical slice](pilot/README.md) | [Pilot demo and product-testing trace](pilot/README.md) | One synthetic shift, SQLite load, station report, and revision-linked quality tests are working. |

The current pod is taken from Mahmoud's portfolio; the merging pod is undecided. The official deadline and agreed roles are not yet known. The plan also records the difference between the catalogue's generated-data examples and the syllabus's actual-data wording.

These planning documents are maintained in the portfolio. The repository for the final project implementation has not yet been selected. Assignments and dates remain proposals until agreed by the team.
