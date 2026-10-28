# Module 1

## 🎯 Learning Goals
By the end of this module, you can:

Explain how this class works — the CBL/PBL philosophy, the portfolio-based Kombinationsprüfung, and the "moving bar" of a first-time course.
Set up your personal GitHub portfolio from the course template, with a clean first commit and a .gitignore that keeps databases and secrets out of Git.
Set up the entire toolchain reproducibly with uv — one fixed Python plus SQLite, DuckDB, Datasette, and more — on Windows, macOS, or Linux, and verify it.
Explain — with a measurement, not a slide — the difference between an embedded database and a client/server database, and why most local apps should not run a server.
Load real rows into SQLite and query them from Python using bound parameters.
Take a first LLM-generated query, run it, and begin the habit that defines this course: verify before you trust.
Module description

what im planning to explore 
im planning on exploring sql more and use it in useful real life applications.

## DURING TASKS MAKING 
# Task 4: SQLite shell tour

The dot-command I found most useful was `.schema reading` because it showed the table's column names and data types. This helped me understand how the readings were stored before writing a query.

I created a table, inserted three readings, and used `GROUP BY` with `MAX(vib)` to find each machine's highest vibration. I also measured the query time and exported the database as SQL.

Evidence:
- [Shell results and timing](shell-tour.txt)
- [SQL export](tour.sql)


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
[Reflection 1](/Reflections/ref01.md)
Module 1 Reflection

During the lecture, I learned why the course focuses on local-first databases, what we are expected to learn, and how the course is organised. I understood that local-first means keeping data on the machine where it is used and starting with an embedded database, such as SQLite, rather than setting up a separate database server unless it is needed.

Discussing databases with my pod and neighbouring pods helped me compare my understanding with my classmates’ perspectives. These discussions helped me understand what a database is, what SQL does, and why a local-first approach can be useful.

While working through Module 1, I refreshed my knowledge of GitHub and learned to open my local repository in VS Code. I installed Python, uv, and the database tools. I also encountered problems, including an incorrectly named .gitignore file and commands that were not recognised after installation. Troubleshooting these problems helped me better understand the difference between my local files and the files saved on GitHub.

I created a small SQLite table, inserted readings, and ran queries to find the highest vibration value for each machine. I also learned to inspect the table structure, measure query time, and export the database as SQL.

SQL Island made SQL more engaging by placing the queries in a story. I practised filtering, sorting, updating and deleting records, joining tables, and calculating totals and averages. Mistakes taught me why quotation marks, exact column names, and conditions such as AND and OR matter.
- Understood how the course works and the idea of local-first databases.
- Learned from discussions with my pod and classmates.
- Set up the tools and refreshed my GitHub knowledge.
- Practised SQL using SQLite and SQL Island.
- Learned to troubleshoot errors and check query results.
