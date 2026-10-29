# Module 1

## 🎯 Learning Goals

By the end of this module, you can:

- Explain how this class works — the CBL/PBL philosophy, the portfolio-based Kombinationsprüfung, and the "moving bar" of a first-time course.
- Set up your personal GitHub portfolio from the course template, with a clean first commit and a .gitignore that keeps databases and secrets out of Git.
- Set up the entire toolchain reproducibly with uv — one fixed Python plus SQLite, DuckDB, Datasette, and more — on Windows, macOS, or Linux, and verify it.
- Explain — with a measurement, not a slide — the difference between an embedded database and a client/server database, and why most local apps should not run a server.
- Load real rows into SQLite and query them from Python using bound parameters.
- Take a first LLM-generated query, run it, and begin the habit that defines this course: verify before you trust.

## Module description

This module introduces local-first databases, SQL, and the way the course is organised. It also covers setting up the tools and documenting practical work in a GitHub portfolio.

## What I'm planning to explore

I want to explore SQL further and understand how to use it in useful, real-life applications.

## During the tasks

### Task 4: SQLite shell tour

The dot-command I found most useful was `.schema reading` because it showed the table's column names and data types. This helped me understand how the readings were stored before writing a query.

I created a table, inserted three readings, and used `GROUP BY` with `MAX(vib)` to find each machine's highest vibration. I also measured the query time and exported the database as SQL.

Evidence:

- [Shell results and timing](../module-01/shell-tour.txt)
- [SQL export](../module-01/tour.sql)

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
