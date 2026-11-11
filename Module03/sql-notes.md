# Module 3 — SQL notes

These notes connect the module concepts with the scripts, saved outputs, and plan comparisons.

## References first

- [Course Module 3](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/03-llm-assisted-sql-and-query-profiling.md): assignment, warehouse setup, safari, and benchmark procedure.
- [SQLite EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html): scans, searches, covering indexes, and temporary B-trees.
- [Python sqlite3 placeholders](https://docs.python.org/3.14/library/sqlite3.html#how-to-use-placeholders-to-bind-values-in-sql-queries): binding values safely.
- [Module 2 setup](../Module02/setup_legacy.sql): the actual legacy schema used by the safari.

## What was looked up

The course source and reflection template were retrieved from GitHub. SQLite's plan documentation and Python's parameter-binding documentation were checked.

## The six clauses

Written order: `SELECT → FROM → WHERE → GROUP BY → HAVING → ORDER BY`.

Logical order: `FROM/JOIN → WHERE → GROUP BY → HAVING → SELECT → ORDER BY`. This explains meaning; the optimizer can choose a different physical execution plan.

`WHERE` filters input rows. `HAVING` filters groups after aggregation. The executed counterexample in [safari-output.txt](safari-output.txt) tries to use `COUNT(*) AS jobs` in `WHERE jobs > 1` and fails with `misuse of aggregate: COUNT()`. Moving the condition to `HAVING COUNT(*) > 1` returns Beier with two jobs.

SQLite accepts some non-aggregate SELECT aliases in WHERE as an extension: the tested `upper(technician) AS tech` example works. Therefore, “every SELECT alias in WHERE fails” is too broad. The aggregate counterexample demonstrates the actual issue without relying on that claim.

## Task A — plan safari

[safari.py](safari.py) rebuilds the Module 2 fixture in memory. It does not change the existing `legacy.db`. [Raw plans, predictions, and results](safari-output.txt) were recorded on Python 3.14.8 / SQLite 3.53.1.

| Predicate | Prediction before index | Actual before | Actual after `ix_job_tech` |
| --- | --- | --- | --- |
| `technician = 'Beier'` | SCAN | SCAN maint_job | SEARCH maint_job USING INDEX ix_job_tech |
| `machine_name = 'cnc-02'` | SCAN | SCAN machine | SCAN machine |
| `technician LIKE '%ei%'` | SCAN | SCAN maint_job | SCAN maint_job |
| `lower(technician) = 'beier'` | SCAN | SCAN maint_job | SCAN maint_job |

The after-index predictions matched these results too. `machine_name` looks like an identifier but has no declared key or index in the legacy schema. The technician index cannot help that other table. A leading wildcard has no fixed prefix for an index range search; the ordinary index also cannot search the computed `lower(technician)` expression. An expression index could support that expression, which is a different experiment.

### Plan vocabulary and covering demo

- **SCAN:** visit the entire table or index rather than narrow to matching keys. A scan can be appropriate when most rows are needed.
- **SEARCH:** use a key or index to visit a subset of rows.
- **COVERING:** the index contains every column needed by this query, avoiding table-row lookups.
- **USE TEMP B-TREE:** temporary work for grouping, ordering, or distinct values.

The two executed demo queries use the same `t(a, b)` table and index `i(a)`. `SELECT a WHERE a = 1` is covering; asking for `b` too requires a table lookup. The raw plan records parent IDs as well as detail text; subqueries make a plan a tree, so it should not always be read as one flat loop list.

## Task B — algebra check

For the safari query:

```sql
SELECT * FROM maint_job WHERE technician = 'Beier';
```

The algebra expression is `σ[technician = 'Beier'](maint_job)`. Selection keeps all columns and filters rows; no projection or join is required. The actual result contains jobs 1 and 3, including the orphan job: this query filters technicians, not machine validity.

The SQL and algebra agree: both select jobs belonging to Beier without changing the columns or validating the machine reference.

## Task 3 — injection and parameter binding

[injection_demo.py](injection_demo.py) and [actual output](injection-output.txt) demonstrate both failures. `O'Brien` breaks the concatenated SQL. The payload `' OR '1'='1` changes the condition and returns every customer. With `WHERE name = ?` and `(name,)`, the same payload is a literal value and returns no match. A separate fixture proves that a legitimate `O'Brien` record can be retrieved safely.

Filtering out apostrophes rejects legitimate names and does not separate SQL code from input values. Hand-written escaping is context-dependent and easy to get wrong, especially when code later handles numeric values or different query forms. Binding delegates value handling to the database driver. Placeholders bind values, not table names, column names, or sort keywords; dynamic identifiers need a fixed allow-list and deliberate SQL construction.

## Curiosities to discuss

| Question | Source and current finding |
| --- | --- |
| Where do recursive setup rows come from? | Course Setup: the seed row is 1; recursive `x + 1` rows continue to the bound. No source table is required. |
| What if `INSERT … SELECT` selects no rows? | Course Setup: zero rows are inserted. This is not an insertion error. |
| Why does `(x % 2000) + 1` refer to an existing customer? | Course Setup: the fixture creates that range, but no foreign key enforces it. |
| What happens at `x = 540`? | Course Setup: remainder 0 builds `'+0 days'`, so the date is 2025-01-01. |
| Why zero-pad the SKU? | Course Setup: fixed-width numeric suffixes sort lexically in numeric order within the width. |
| Why do all four lines of an order repeat the same product and quantity? | Course Setup: line numbers differ by 60,000, which is divisible by 500 and 4. They are four stored lines; removing duplicates changes revenue. |
| Can an index slow a report down? | Course Task 2 and [benchmark evidence](benchmark-results.md): compare the actual plan and median, not just the presence of an index. |
| Does wrapping a date always rule out indexes? | Task 2 tests the ordinary date-column index. An index on the expression itself would be a different case. |
| Why do only some customers have late orders? | Course generator: order status uses modulo 5 and customer assignment modulo 2,000; the synthetic data has strong correlations. |

## Task C — pod exchange and questions

For the next pod exchange, compare SQLite versions and plans for the same query. Useful questions are why an indexed report can be slower, why the technician index does not help a leading wildcard, and when a covering index avoids reading the table.
