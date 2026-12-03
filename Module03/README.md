# Module 3 — LLM-Assisted SQL and Query Profiling

## Learning Goals

From the [course learning goals](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/03-llm-assisted-sql-and-query-profiling.md). Task titles below open the corresponding files or evidence sections.

<a id="lg1"></a>
### LG1 — Queries

Build complex **DQL** queries: joins, aggregation with `GROUP BY`/`HAVING`, subqueries, and window functions.

**Evidence:** [Task 1 — Reporting queries](queries.sql) · [Task 4 — Relational algebra](algebra.md) · [Task 5 — Subquery and window rewrites](queries.sql)

<a id="lg2"></a>
### LG2 — Plans

Read **`EXPLAIN QUERY PLAN`** as *primary evidence*: say what the engine will do for a given query, tell a `SCAN` from a `SEARCH`, and a table lookup from a covering index.

**Evidence:** [Task 2 — Inspect query plans](query-plans.txt)

<a id="lg3"></a>
### LG3 — Benchmarking

**Benchmark** the effect of an index and explain when the planner ignores one.

**Evidence:** [Task 2 — Benchmark indexes](benchmark-results.md)

<a id="lg4"></a>
### LG4 — Verification

Generate a query with an **LLM**, then **verify** it: correctness, performance, and edge cases.

**Evidence:** [Task 1 — Generate and verify SQL](README.md#task-1--generated-query-and-verification) · [Verification and benchmark script](bench.py)

<a id="lg5"></a>
### LG5 — Security

**Prevent SQL injection** with bound parameters and demonstrate why string concatenation is exploitable.

**Evidence:** [Task 3 — Demonstrate and prevent SQL injection](injection_demo.py)

## Module description and status

This module follows the [IoT Empire HSBI Databases assignment](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/03-llm-assisted-sql-and-query-profiling.md). The technical tasks, including optional Task 5, are documented with executed queries, saved plans, and measured timings. [Plan predictions](predictions.md) can be compared with the actual results.

[Reflection 3](../Reflections/ref03.md) brings together the main takeaways. The discussion questions in the SQL notes are available for the next pod exchange.

## Reproduce the work

Run from the portfolio root with Python 3.14. The scripts use only the standard library:

```powershell
python -X utf8 Module03/bench.py
python -X utf8 Module03/injection_demo.py
python -X utf8 Module03/safari.py
```

`bench.py` creates a fresh in-memory warehouse and replaces its three evidence files: `benchmark-results.md`, `benchmark-results.json`, and `query-plans.txt`. It runs five samples per case by default; fewer than three are rejected. The injection demo reads an existing `Module03/warehouse.db` read-only if present, otherwise uses an in-memory rebuild. The safari needs the existing `Module02/setup_legacy.sql` and builds a separate in-memory copy. Neither script changes an existing database.

To save the course warehouse as a local SQLite file for manual practice, run:

```powershell
sqlite3 Module03/warehouse.db ".read Module03/setup.sql"
```

**This setup command resets those four tables if the file already exists.** Use only the Module 3 practice database. Database files are already ignored by the portfolio's `.gitignore`.

The executed evidence uses Python **3.14.8** and SQLite **3.53.1**. Plans and timings can differ on another version or machine. The local portfolio's old Python launcher was unavailable, so these runs used an isolated Python 3.14 runtime. No project dependencies or lock files were changed.

## Setup — warehouse fixture

[setup.sql](setup.sql) preserves the course generator: 2,000 customers, 500 products, 60,000 orders, and 240,000 order lines. Counts are asserted by the benchmark.

The schema intentionally has no foreign keys yet and stores product prices as REAL. The generator makes four identical line records for each order; all four contribute to revenue. This synthetic dataset is strongly correlated and is not evidence of how a production workload will perform.

## [Task 1 — generated query and verification](queries.sql)

The exact course prompt used as the generation specification was:

> SQLite schema: `customer(customer_id, name, city)`, `product(product_id, sku, price)`, `orders(order_id, customer_id, ordered_on, status)`, `order_line(order_id, product_id, qty)`. Write a query that returns, for each city, the number of distinct customers and the total revenue (sum of `qty*price`) of orders placed in 2025, ordered by revenue descending.

The `dashboard` section of [queries.sql](queries.sql) matches the course reference query. The interpretation is purchasing customers with qualifying lines; cities with no qualifying purchases are absent. Revenue uses the fixture's product price because the schema has no price-at-order field.

The pre-run prediction expected a scan of order lines, primary-key searches of orders, customers, and products, and temporary B-trees. The actual baseline plan matched: `SCAN ol`, primary-key searches of `o`, `c`, and `p`, plus temporary B-trees for `GROUP BY`, `COUNT(DISTINCT)`, and `ORDER BY`. See [raw plans](query-plans.txt).

The result was checked against a separate Python reconstruction using integer cents, not another copy of the same SQL join. A small edge fixture tests both year boundaries, repeated customers, repeated lines, no-order customers, orders without lines, and decimal values. These checks prove the tested behavior; they do not add foreign-key constraints or solve historical pricing.

| City | Distinct purchasing customers | Revenue |
| --- | ---: | ---: |
| Bielefeld | 500 | 11,242,176.00 |
| Gütersloh | 500 | 8,422,344.00 |
| Münster | 500 | 5,493,504.00 |
| Paderborn | 500 | 2,815,656.00 |

## [Task 2 — index benchmark](benchmark-results.md)

[Executed benchmark table](benchmark-results.md) · [Every sample and check](benchmark-results.json) · [Raw plans](query-plans.txt) · [Optimization prompt and response](optimization.md).

The course asks both to test each index independently and to add indexes one at a time. The script does both: it resets secondary indexes between independent cases, then starts again and adds the three cumulatively. All conditions run in one process and connection with the same timer. Each plan is collected before timing. One untimed warm-up precedes five timed runs, including result fetching. Statement caching is disabled so index changes cannot leave a stale cached EXPLAIN result.

The single-day lookup uses five batches of 100 executions, with batch time divided by 100. These are warm in-memory measurements, not disk or command-startup timings. See the generated table for actual values.

### What the plans show

- Each index by itself leaves the dashboard's scan-first plan unchanged in this run. Lower observed medians in those cases do not prove that the index helped; cache warmth, runtime variation, and measurement order can affect timings.
- Combining the date index and the order-line order index changes the dashboard to indexed date and line searches. The measured report becomes slower: many row lookups cost more than the scan-first approach for this broad selection.
- Adding `ix_orderline_product` does not make it appear in the dashboard plan. The dashboard reaches `product` through its integer primary key. The direct `product_id = 42` control uses the new line-product index, showing that it is useful for a different query.
- The single-day lookup changes from `SCAN orders` to `SEARCH orders USING INDEX ix_orders_ordered_on`. It returns the same 111 rows and becomes substantially faster.
- Wrapping the date column in `date()` returns those same rows but restores a scan with this ordinary column index. This does not rule out a separate expression index.

The timings are observations from this environment. The plan change explains the mechanism; a small millisecond difference alone is not proof of improvement.

## [Task 3 — injection drill](injection_demo.py)

[Demo](injection_demo.py) · [Actual output](injection-output.txt) · [Explanation of binding and escaping](sql-notes.md#task-3--injection-and-parameter-binding).

The vulnerable query fails on `O'Brien` and returns all 2,000 customers for `' OR '1'='1`. The bound query returns no rows for the payload. A separate positive fixture confirms that binding also retrieves a legitimate name containing an apostrophe. The exercise does not alter an existing warehouse file.

## [Task 4 — relational algebra](algebra.md)

[The expression and comparison](algebra.md) use selection, joins, projection, grouping, and an explicit ordering extension. The explanation preserves SQL's repeated-row semantics and distinguishes logical meaning from the physical plan.

## [Task 5 — late-order rewrites (stretcher)](queries.sql)

The supplied grouped query is the default baseline, with correlated and window rewrites alongside it in [queries.sql](queries.sql). All three return **400 customers with 30 late orders each**. The report covers all dates, as specified in Task 5; it does not inherit the dashboard's 2025 filter. An added customer-ID tie-break makes equal-count output deterministic.

- **Grouped query:** the clearest expression of “one count per customer with late orders.” It filters and groups once.
- **Correlated query:** reads naturally as a per-customer count, but can repeatedly scan orders. `EXISTS` excludes zero-late customers so it matches the original inner join. A composite `(customer_id, status)` index supports both the existence test and the count.
- **Window query:** calculates a count on each matching row; `DISTINCT` then collapses repeated customer rows. It requires extra work here and is less direct than grouping, but window functions are useful when row-level details must remain visible.

The benchmark saves unindexed plans for all three. Timings use the same composite index for every form; the large unindexed correlated workload is deliberately not timed. Equivalence is checked against the deterministic generator and against an edge fixture with different counts and zero-late customers. The grouped form is the simplest choice for this report.

## Pod study and reflection

[SQL notes](sql-notes.md) include the executed plan safari, covering-index demo, clause-order counterexample, algebra example, and source-linked curiosities. [Reflection 3](../Reflections/ref03.md) connects these results with the main lessons from the module.
