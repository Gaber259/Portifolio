# Task 2 — optimization prompt and response

This exchange was recorded after the initial exploratory benchmark. The final saved benchmark was then rerun after this response. [predictions.md](predictions.md) retains the predictions recorded before the first run.

## Optimization prompt

> Optimize the SQLite city revenue query in Module03/queries.sql. Which indexes would you test, and why might they fail to speed up this aggregate report? Keep the same output and propose a selective query to check that the date index works.

## Proposed optimization

> Keep the dashboard SQL and its half-open 2025 date range unchanged. Test `CREATE INDEX ix_orders_ordered_on ON orders(ordered_on);` for the date filter, `CREATE INDEX ix_orderline_order ON order_line(order_id);` for matching lines to orders, and `CREATE INDEX ix_orderline_product ON order_line(product_id);` as a hypothesis for product-related joins. Measure each alone and then cumulatively. The broad 2025 range and aggregation over many lines may favor a sequential line scan; extra indexed lookups can be slower. The product index may be unused because the query reaches each product by its primary key. Check a selective case: `SELECT o.order_id, o.ordered_on, c.name FROM orders o JOIN customer c ON c.customer_id=o.customer_id WHERE o.ordered_on='2026-02-14';`. Compare its plan and amortized timing before/after the date index, preserve result equality, and compare `date(o.ordered_on)='2026-02-14'` as a negative control.

## Verification

The final run of [bench.py](bench.py) tests these suggestions independently and cumulatively, verifies equivalent result hashes, and records actual plans and all five timing samples per condition. [benchmark-results.md](benchmark-results.md) summarises the observations; [query-plans.txt](query-plans.txt) contains the raw plans. A suggestion is not treated as evidence that an index helps.
