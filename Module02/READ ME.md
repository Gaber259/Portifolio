# Module 2

## Learning Goals

From the [course learning goals](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/02-data-contracts-and-legacy-schemas.md). Task titles below open the corresponding files or evidence sections.

<a id="lg1"></a>
### LG1 — Model

Reconstruct an **ER/EER model** (entities, attributes, keys, relationships, cardinalities) from an undocumented SQL schema.

**Evidence:** [Task 1 — Reconstruct the ER model](er-audit.md). Diagram and entity notes are saved; the dedicated cardinality-count evidence remains pending.

<a id="lg2"></a>
### LG2 — Integrity

Identify **integrity defects** — missing foreign keys, orphan rows, redundant data, normalization violations — with queries, not intuition.

**Evidence:** [Task 2 — Prove integrity defects](integrity-audit.md)

<a id="lg3"></a>
### LG3 — Keys

Distinguish an **entity relationship** from an attribute, and a **surrogate key** from a natural key, and justify the choice.

**Evidence:** [Task 1 — Explain entities, relationships, and keys](er-audit.md)

<a id="lg4"></a>
### LG4 — Contract

Express a schema as a **code-first data contract** (Pydantic / SQLAlchemy) that an application can enforce.

**Evidence:** [Task 3 — Write the data contract](contract.py)

<a id="lg5"></a>
### LG5 — Requirements

Write the **requirements the schema forgot**: the business rules nobody encoded.

**Evidence:** [Task 2 — Identify missing business rules](integrity-audit.md) · [Task 3 — Encode the rules](contract.py) · [Task 4 — Enforce inheritance rules](inheritance.md)

## Module description

### Database Modeling and Integrity

This module is about understanding the structure behind a database, finding problems with queries, and expressing a better design in code. The starting database contains deliberate mistakes so their effects can be tested.

The work below was prepared with AI assistance. The integrity queries were run against the local database, and the contract and inheritance alternatives were checked with executable tests. A personal reflection and the remaining evidence are listed separately below.

*The exploration paragraph, personal task notes, and reflection below are provisional examples based on the module topics; they are to be revised after personal review. Technical evidence and task-status statements describe the actual saved work.*

## What I'm planning to explore

I want to explore how a clear database model and well-defined rules can make information more reliable. My focus is to connect the ER diagram, the SQL queries, and the application models, then practise applying these ideas to useful real-life examples.

## DURING TASKS MAKING

### Setup: The legacy database

The starting schema contains three tables: `machine`, `part`, and `maint_job`, with four rows in each. It includes duplicate part numbers, a job referring to a missing machine, prices stored as text, an invalid installation date, and a comma-separated parts list.

Evidence:

- [SQL setup script](setup_legacy.sql)

`legacy.db` stays on the laptop and is ignored by Git. The setup script can rebuild it. The original database remains deliberately flawed; the later schema examples do not migrate its data.

### [Task 1: Reconstruct the ER model](er-audit.md)

The reconstructed model identifies Machine, Part, MaintenanceJob, and Technician, with their attributes and proposed primary keys. It shows the intended one-to-many relationships from machines and technicians to maintenance jobs, and the many-to-many relationship between jobs and parts.

Evidence:

- [ER diagram, entity list, proposed keys, and assumptions](er-audit.md)

**Status: partly complete.** The diagram and entity list are saved. The counting queries and measured cardinality findings still need to be added; the diagram alone does not prove the relationships.

### My notes on Task 1 — provisional sample

The ER diagram gives me a clear starting point for thinking about the entities and their connections. I want to become more confident choosing keys and explaining one-to-many and many-to-many relationships.

### [Task 2: Prove the integrity defects](integrity-audit.md)

The five queries were executed and their actual results were saved:

| Defect | Evidence from the database |
| --- | --- |
| Orphan maintenance job | Job 3 refers to `cnc-05`, which does not exist in `machine`. |
| Duplicate natural key | `P-1003` occurs twice in `part`. |
| Prices compared as text | The under-`'15'` filter returns `12.50` but wrongly leaves out both `9.90` rows. |
| Malformed installation date | `RANDOM-NAME` has `installed = 'unknown'`. |
| Parts list used as a join key | Job 1 disappears from the join because it contains two part numbers; job 2 appears twice because of the duplicate part record. |

Evidence:

- [Queries, results, explanations, and production-impact notes](integrity-audit.md)
- [Runnable SQL, including supporting checks](integrity-checks.sql)
- [Actual query outputs and timing measurements](integrity-results.txt)

**Status: complete.** The checks were read-only and did not repair the legacy database.

### My notes on Task 2 — provisional sample

The examples highlight why checking the returned records matters. A useful lesson is to compare the query output with the intended question and explain how each defect could affect a real application.

### [Task 3: Write the data contract in code](contract.py)

The Pydantic models validate application inputs, including positive machine IDs, the `SN-` serial-number prefix, and real dates. SQLAlchemy defines the corrected tables with primary keys, required columns, a unique serial number, and foreign-key references. The `job_part` table represents each job-part association as its own row.

Evidence:

- [Python data contract](contract.py)
- [Generated SQL table definitions](contract-ddl.sql)
- [Contract verification results](contract-verification.txt)

**Status: complete.** The code builds all four tables in memory. Checks rejected invalid machine inputs, duplicate keys, missing required values, and orphan references when foreign-key enforcement was enabled.

SQLite needs `PRAGMA foreign_keys=ON` on every connection for foreign-key enforcement. Its date and numeric declarations do not replace application validation. The supplied course contract keeps `technician` as text; the separate Technician entity in the conceptual ER diagram is not implemented in this contract.

### My notes on Task 3 — provisional sample

The contract connects the design to rules an application and database can enforce. I want to understand which checks belong in Pydantic, which belong in SQL constraints, and how the junction table represents the parts used by a job.

### [Task 4: Model inheritance and prove it — stretcher](inheritance.md)

Two alternatives model CNC mills and injection molders as kinds of Machine:

1. **One table:** a `machine_type` discriminator selects the subtype, and CHECK constraints enforce the appropriate attributes.
2. **Separate tables:** a common Machine parent has CNC-mill and injection-molder child tables; foreign keys and triggers enforce references and disjointness.

The documented assumption is **partial and disjoint**: generic machines are allowed, but a machine cannot be both subtypes. Both alternatives accepted valid examples and rejected all 26 invalid-change checks.

Evidence:

- [Full comparison, assumptions, and decision](inheritance.md)
- [Single-table schema](inheritance-single-table.sql)
- [Separate-table schema](inheritance-separate-tables.sql)
- [Executable proof](prove_inheritance.py)
- [Actual proof results](inheritance-results.txt)

**Decision:** I would ship the single-table alternative for these two small subtypes because one discriminator and explicit CHECK constraints enforce disjointness without additional joins or cross-table triggers.

**Status: complete.** These alternatives were tested in separate in-memory databases and did not change `legacy.db`.

### My notes on Task 4 — provisional sample

The comparison helps me think about simplicity, extra joins, and how subtype rules are enforced. For a small example, the single-table approach is easier to follow, while separate tables offer a clearer separation of subtype attributes.

### Task 5

**Status: not documented yet.** The Task 5 instructions have not been provided in this working session, so no implementation or completion is claimed here.

## Reflection 2

[Open the separate reflection page](../Reflections/ref02.md)

*Provisional sample reflection based on the module topics. This is an illustrative first-person draft to revise after personal review and practice.*

During Module 2, I explored how the structure of a database affects the quality of its data and the reliability of its results. The maintenance example connected the ideas to machines, replacement parts, technicians, and maintenance jobs. It helped me think about the rules a database needs so its records make sense together.

The ER-modeling task introduced a way to organise the main entities, their attributes, and their relationships before implementing tables. I started looking at how primary keys identify records and how foreign keys connect them. The many-to-many relationship between jobs and parts was especially useful for understanding why some relationships need their own table.

The integrity examples showed how small design problems can lead to misleading answers. Missing machine references, duplicate part numbers, prices stored as text, invalid dates, and comma-separated lists each cause a different problem. A point I want to remember is that a query can run without an error and still return an incomplete or incorrect result. Looking at what a query actually returns is therefore an important part of checking it.

The data-contract task introduced Pydantic and SQLAlchemy as ways to express rules in code. I began separating the checks an application makes on incoming values from the constraints a database applies to its stored records. Required fields, unique keys, foreign keys, and valid dates all contribute to a more reliable design. The job_part table also provided a clearer way to represent several parts used in one maintenance job.

The inheritance task explored how different machine types can share common attributes while keeping their own specific information. I compared the idea of one table with a type column against separate parent and subtype tables. The single-table approach seems easier to manage for two small subtypes, while separate tables keep their attributes more clearly separated. I also considered why the design needs to prevent a machine from belonging to two incompatible subtypes.

The most challenging part was connecting the diagram, the SQL, and the Python models into one picture. Breaking the work into smaller steps made the purpose of each part easier to follow. Organising the scripts, query results, and explanations in the portfolio also gives me examples to return to when practising. Git and GitHub help keep those changes recorded and available.

AI can help explain unfamiliar syntax and suggest possible designs, but I need to check its suggestions against the task and the database. Useful checks include reading the query output, comparing it with the expected records, and testing whether invalid inputs are rejected. My aim is to understand why a solution works and explain the choices in my own words.

My main takeaway is that good database design helps prevent mistakes before they spread into reports or application behaviour. I want to continue practising joins, relationship modeling, and constraints so I can move from following examples to creating and checking my own solutions.

- Understood how an ER diagram connects machines, parts, maintenance jobs, and technicians.
- Felt proud of understanding these relationships and how they helped explain the provided defects.
- Learned why missing references, duplicates, incorrect data types, and lists inside columns cause problems.
- Explored how keys, constraints, and validation can prevent bad data.
- Compared two ways to organise different machine types.
- Recognised why query results and AI suggestions need checking.


