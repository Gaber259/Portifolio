# Module 3 Report: SQL Query Verification, Profiling and Security

**Mahmoud Gaber · HSBI Databases Portfolio · 11 November 2026**

## Introduction

Module 3 focused on checking whether a SQL query gives the right answer, how efficiently it runs, and whether it handles input safely. A query returning a plausible result is not enough. Its joins, filters, aggregation, and execution plan must also match the question being asked.

The practical work used a warehouse dataset containing 2,000 customers, 500 products, 60,000 orders, and 240,000 order lines. The experiments ran with Python 3.14.8 and SQLite 3.53.1. The main report calculated the number of distinct purchasing customers and total revenue for each city from orders placed in 2025.

## Query correctness

The report joined customers, orders, order lines, and products. A half-open date range included orders from 1 January 2025 and excluded orders from 1 January 2026 onward. `COUNT(DISTINCT customer_id)` prevented customers from being counted repeatedly through their orders and order lines, while revenue was calculated as the sum of quantity multiplied by product price.

The query counted customers with qualifying order lines, rather than every registered customer in a city. Its results were:

| City | Distinct purchasing customers | Revenue |
| --- | ---: | ---: |
| Bielefeld | 500 | 11,242,176.00 |
| Gütersloh | 500 | 8,422,344.00 |
| Münster | 500 | 5,493,504.00 |
| Paderborn | 500 | 2,815,656.00 |

An independent Python calculation using integer cents confirmed these totals. A smaller test dataset checked date boundaries, repeated customers, duplicate order lines, and customers without qualifying purchases. This was important because the course generator produces repeated line values that must still contribute separately to revenue. [Query results and verification evidence](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module03/benchmark-results.md).

## Query plans and index performance

`EXPLAIN QUERY PLAN` showed that the original report scanned the order-line table and used primary-key lookups for the related tables. Temporary B-trees supported grouping, distinct counting, and sorting. Indexes were tested both individually and cumulatively, with five measured runs per condition after a warm-up.

| Query and condition | Median time |
| --- | ---: |
| Revenue report without secondary indexes | 124.270 ms |
| Revenue report with date and order-line order indexes | 237.702 ms |
| Single-day lookup without a date index | 3.675 ms |
| Single-day lookup with a date index | 0.143 ms |

The combined indexes changed the revenue report's plan but made it slower in this run. In contrast, the date index made the selective single-day lookup approximately 25.78 times faster, while returning the same 111 rows. Wrapping the date column in `date()` prevented a selective search using that ordinary column index.

These results show why an index must be judged against a specific query. The single-day lookup needed a small subset of orders, while the revenue report still performed broad aggregation. The measurements used a warm in-memory database, so they describe this local experiment rather than cold disk access or production performance. The short lookup timings used batches of 100 executions to make measurement more reliable. [Raw query plans](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module03/query-plans.txt).

## SQL injection and safe input

The security exercise demonstrated two problems with building SQL through string interpolation. The legitimate name `O'Brien` caused a syntax error, and the payload `' OR '1'='1` changed the query's meaning and returned all 2,000 customers.

Using `WHERE name = ?` with a bound parameter kept the input separate from the SQL structure. The malicious payload then returned no matching rows, while a separate fixture confirmed that a legitimate name containing an apostrophe could still be retrieved. The lesson is to bind values rather than attempt to remove or manually filter problematic characters. [Executed injection demonstration](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module03/injection-output.txt).

## Relational algebra and alternative query forms

The revenue query was also expressed through selection, joins, grouping, projection, and ordering. This connected the query's logical meaning with its SQL representation without assuming that SQLite must execute the joins in the written order.

The optional exercise compared grouped, correlated-subquery, and window-function versions of a late-order report. All returned the same 400 customers with 30 late orders each. Preserving the result required excluding zero-late customers from the correlated version and collapsing repeated customer rows in the window version. [SQL implementations](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module03/queries.sql).

## Conclusion

Module 3 showed that correctness, performance, and security need separate checks. Independent calculations and boundary tests support correctness; query plans and repeated timings support performance conclusions; bound parameters protect value handling. The main takeaway is to verify what a query does before trusting either its output or an optimization suggestion.
