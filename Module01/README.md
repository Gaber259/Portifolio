# Module 1

## Learning Goals

From the [course learning goals](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/01-introduction-and-local-first.md). Task titles below open the corresponding files or evidence sections.

<a id="lg1"></a>
### LG1 — Orientation

Explain how this class works — the CBL/PBL philosophy, the portfolio-based **project work** assessment, and the "moving bar" of a first-time course.

**Evidence:** [Opening activity — Course orientation](README.md#reflection-1)

<a id="lg2"></a>
### LG2 — Portfolio

Set up your personal GitHub portfolio from the course template, with a clean first commit and a `.gitignore` that keeps databases and secrets out of Git.

**Evidence:** [Task 1 — Create the portfolio](../README.md) · [Task 2 — Git and Markdown links](../README.md#task-pod-and-teammates) · [Ignore local files](../.gitignore)

<a id="lg3"></a>
### LG3 — Toolchain

Set up the entire toolchain reproducibly with **`uv`** — one fixed Python plus SQLite, DuckDB, Datasette, and more — on Windows, macOS, or Linux, and verify it.

**Evidence:** [Task 3 — Verify the toolchain](../uv-check.py) · [Environment dependencies](../pyproject.toml)

<a id="lg4"></a>
### LG4 — Architecture

Explain — with a measurement, not a slide — the difference between an **embedded** database and a **client/server** database, and why most local apps should not run a server.

**Evidence:** [Task 4 — SQLite shell measurements](../module-01/shell-tour.txt) · [Module 6b Task 1 — Local concurrency fallback](../Module06b/README.md#task-1--two-writers-and-the-boundary). Local evidence is available; a measured remote-server comparison is not recorded.

<a id="lg5"></a>
### LG5 — Ingestion

Load real rows into SQLite and query them from Python using **bound parameters**.

**Evidence:** [Task 6 — Load telemetry](../module-01/generate_telemetry.py/load_telemetry.py) · [Task 6 — Query results](../module-01/task6-evidence.md) · [Task 5 — SQL Island practice](sql-island.md)

<a id="lg6"></a>
### LG6 — Verification

Take a first LLM-generated query, run it, and begin the habit that defines this course: **verify before you trust**.

**Evidence:** [Task 7 — Verify the generated query](../module-01/task7-verification.md)

## Module description

This module introduces local-first databases, SQL, and the way the course is organised. It also covers setting up the tools and documenting practical work in a GitHub portfolio.

## What I'm planning to explore

I want to explore SQL further and understand how to use it in useful, real-life applications.

## During the tasks

### [Task 4: SQLite shell tour](../module-01/shell-tour.txt)

The dot-command I found most useful was `.schema reading` because it showed the table's column names and data types. This helped me understand how the readings were stored before writing a query.

I created a table, inserted three readings, and used `GROUP BY` with `MAX(vib)` to find each machine's highest vibration. I also measured the query time and exported the database as SQL.

Evidence:

- [Shell results and timing](../module-01/shell-tour.txt)
- [SQL export](../module-01/tour.sql)
- [Task 4 screenshots](pictures/README.md#task-4-sqlite-shell-tour)

### [Task 5: SQL Island](sql-island.md)

The completion certificate is saved. The four personal written answers requested by the course still need to be added.

Evidence:

- [SQL Island certificate and written-answer questions](sql-island.md)
- [Completion certificate image](pictures/image-3.png)

### [Task 6: Load telemetry and query it](../module-01/task6-evidence.md)

The existing generator and loader are saved inside `module-01/generate_telemetry.py/`. The populated database is beside those scripts; the separate `module-01/telemetry.db` is not the populated source used for this evidence.

Fresh read-only checks returned **172,800 readings**, with **57,600 for each machine**, and **11,714 readings above 2.0 mm/s**. The evidence page records all three query outputs, measured timings, the database size, and an independent CSV cross-check. These are technical verification results prepared from the existing data.

Evidence:

- [Generator](../module-01/generate_telemetry.py/generator.py)
- [Loader](../module-01/generate_telemetry.py/load_telemetry.py)
- [Three SQL queries](../module-01/task6-queries.sql)
- [Executed results, timings, file size, and row count](../module-01/task6-evidence.md)

### [Task 7: Verify an AI-generated query](../module-01/task7-verification.md)

The technical verification records the exact prompt, initial and revised SQL, query results, `EXPLAIN QUERY PLAN` outputs, and tests around midnight. It makes the interpretation of overnight explicit: **18:00 inclusive to 06:00 exclusive**. Both result sets were checked independently against the source CSV.

The technical evidence is saved. A short personal paragraph explaining the checks in my own words still needs to be added after reviewing or repeating them.

Evidence:

- [Prompt, results, query plans, boundary tests, and verification findings](../module-01/task7-verification.md)
- [Initial and revised SQL](../module-01/task7-queries.sql)
- [Reproducible technical verification script](../module-01/verify_task6_7.py)

## Task Inspirations

- Inspiration 1
- Inspiration 2

## Task Personal Profile

## Task What is IoT

Domains and included areas:

-
-


Commonly used (data) protocols:

-
-

Typical devices (appliance or micro controller):

-
-

Challenges:

-
-

## Reflection 1

[Reflection page](../Reflections/ref01.md)

During Module 1, I learned how the course is organised, what we are expected to learn, and why it focuses on local-first databases. I understood that this approach keeps data on the machine where it is used and starts with an embedded database such as SQLite, with a separate server added when it is needed.

Discussions with my pod and neighbouring pods helped me compare my understanding with my classmates' perspectives. Sharing our ideas made the concepts of databases, SQL, and local-first applications clearer.

I also refreshed my GitHub knowledge and learned how to open my local repository in VS Code. I installed Python, uv, and the database tools, then worked through problems with the `.gitignore` filename and commands that were not recognised after installation. Troubleshooting these issues helped me understand the difference between files on my laptop and the versions saved on GitHub.

For the SQLite exercise, I created a table, inserted readings, and used a query to find the highest vibration value for each machine. I also practised checking the table structure, measuring query time, and exporting the database as SQL.

SQL Island made practising SQL more engaging by putting the queries into a story. I worked with filtering, sorting, updating and deleting records, joining tables, and calculating totals and averages. The mistakes I made helped me understand why quotation marks, exact column names, and the way `AND` and `OR` are combined matter.

### Main takeaways

- Understood how the course works and the idea of local-first databases.
- Learned from discussions with my pod and classmates.
- Set up the tools and refreshed my GitHub knowledge.
- Practised SQL using SQLite and SQL Island.
- Learned to troubleshoot errors and check query results.
