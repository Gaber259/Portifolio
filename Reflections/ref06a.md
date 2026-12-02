# Reflection 6a — choose the engine for the workload

## Take-away

The main point I want to remember is that an engine can be fast for reporting and slow for individual operations. DuckDB reduced the dashboard from about 2,447 ms to 62 ms on the two-million-row history, but SQLite was much faster for 1,000 individual inserts and lookups. I would keep current operational data in SQLite and use a verified analytical copy when the reporting workload justifies it.

## What was useful?

The experiments connect storage to query execution. Parquet compressed the repeated values strongly, and the plan showed that the dashboard needed four of the seven columns. The ZSTD copy reduced the Snappy size by another 40.46% without changing any row. Comparing complete contents gave stronger evidence than matching only the count and total.

## What needs care?

Equivalent-looking SQL can give different results across engines. SQLite needs the format string first in strftime; using the course's DuckDB argument order in SQLite produced NULL. The monthly count also counts job-part rows, not jobs. These details matter before comparing speed.

The plan needs careful reading too. Only 350 dashboard groups came out, but grouping still processed two million input rows and took more time than scanning. For the monthly report, the projection calculating the month was the largest measured operator. Small output does not mean little work.

## Exploration and limits

The point-operation test exposed a transaction-policy difference in the course example. Adding matched transactions made the comparison clearer, and executemany improved insertion without making DuckDB the winner. The tests used in-memory stores, so they do not prove power-loss durability or performance on a remote server.

A compressed copy introduces another responsibility: freshness. A report that is fast but silently old can lead to the wrong decision. The memo specifies a verified refresh and visible snapshot time, but no scheduler or monitoring service is deployed. The core homework is complete; the optional intense-track refresh implementation remains an extension.

## Discussion and verification

For a pod discussion, I would ask how old a report can be before it becomes unsafe for the intended decision, and who should notice a missed refresh. No live peer discussion or instructor feedback is recorded here. The evidence comes from repeated timings, independent aggregation, full-row comparisons, boundary fixtures, and the saved plans. The course examples and official SQLite and DuckDB documentation helped explain those results; there is no claimed contribution to the teaching repository.
