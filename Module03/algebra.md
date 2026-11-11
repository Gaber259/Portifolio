# Task 4 — one query, from algebra to plan

The query is the 2025 city revenue report in [queries.sql](queries.sql). It counts **distinct customers with matching order lines in 2025**, not all registered customers in each city. The inner joins omit customers without qualifying orders and orders without lines. Product prices are current fixture prices; the schema has no historical sale-price column.

Let `C = customer`, `O = orders`, `L = order_line`, and `P = product`.

```text
O2025 = σ[ordered_on >= '2025-01-01' ∧ ordered_on < '2026-01-01'](O)
J = ((C ⋈[C.customer_id = O2025.customer_id] O2025)
        ⋈[O2025.order_id = L.order_id] L)
        ⋈[L.product_id = P.product_id] P
G = γ[C.city;
      COUNT_DISTINCT(C.customer_id) → customers,
      SUM(L.qty * P.price) → revenue](J)
Result = τ[revenue DESC](π[city, customers, revenue](G))
```

This uses **extended, bag-aware relational algebra**. `γ` expresses aggregation, `COUNT_DISTINCT` removes repeated customer IDs within each group, and `τ` expresses ordering, which classical relational algebra does not model. The four stored lines per order must remain four rows when summing revenue; classical set projection must not silently deduplicate them.

The filter selects a half-open year interval. Joins connect each order to its customer and each line to its order and product. Grouping produces one row per city. Distinct counting prevents customers with several orders or lines from being counted repeatedly. Projection chooses the three output columns and sorting places the largest revenue first.

This is the query's meaning, not a required physical loop order. SQLite may start from the order lines and look up the other rows by primary key. The raw plans in [query-plans.txt](query-plans.txt) show the chosen execution order and temporary aggregation work. The correctness checks in [bench.py](bench.py) compare results independently and cover year boundaries and missing qualifying rows.
