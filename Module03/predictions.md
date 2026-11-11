# Plan predictions

The following hypotheses were recorded before the first benchmark run. The task
prompt and interpretation are in the Module 3 documentation. Actual plans and
results are saved separately for comparison.

- Dashboard, without secondary indexes: scan `order_line`, then search `orders`,
  `customer`, and `product` by integer primary key. Temporary B-trees likely for
  grouping, `COUNT(DISTINCT ...)`, and final revenue ordering.
- Date index alone: the dashboard may retain the same scan-first plan because
  most orders fall in 2025. The index is expected to help a single-day lookup.
- Order-line order index: may change join order and add indexed line lookups;
  more lookups do not guarantee a lower runtime.
- Order-line product index: likely unused by the dashboard but useful when
  filtering `order_line.product_id` directly.
- `date(ordered_on)` should prevent a selective search of the ordinary date
  index; a scan is expected even when that index exists.
- Late report: grouped form should scan orders before indexing; correlated form
  risks repeated scans. An index on `(customer_id, status)` should make the
  correlated lookups selective. The window form likely sorts and deduplicates.

Correctness expectations: count each purchasing customer once per city, include
2025-01-01 and 2025-12-31, exclude 2026-01-01 and earlier years. Preserve every
line, including duplicates in the course generator. Cities without qualifying
order lines are absent under the chosen INNER JOIN interpretation.
