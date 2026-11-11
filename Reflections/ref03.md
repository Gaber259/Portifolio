# Reflection 3 — Checking SQL before trusting it

## Take-away

My main takeaway is that a query can run successfully and still give the wrong answer. Before trusting a result, I need to check what the query counts, which rows it includes, and whether the joins change the meaning. In the city report, `COUNT(DISTINCT customer_id)` matters because one customer can appear through several orders and order lines.

I also want to remember that an index is useful for a particular query, not automatically for every query on a table. The single-day lookup improved substantially with the date index, while the full revenue report became slower with the combined indexes. Checking the plan helps explain that difference.

## What was good?

The most useful part of the module is the connection between the SQL, the query plan, and the measurement. Seeing `SCAN` change to `SEARCH` makes the purpose of an index concrete. Repeating the measurements and using the median also gives a more useful comparison than relying on one timing.

The injection example gives another clear comparison. A name containing an apostrophe breaks the unsafe query, and the test payload returns every customer. Bound parameters handle both cases correctly without removing characters from the input.

## What was difficult?

The most challenging idea is separating a query's meaning from the way SQLite executes it. The written order of the joins does not tell me which table SQLite will read first. I need to follow the plan instead of assuming that the query runs from top to bottom.

The late-order rewrites also require care. A correlated count can include customers with zero late orders unless they are filtered out. A window function repeats the count on each matching row, so the final report needs one row per customer. Different SQL is only a valid rewrite if it preserves the original result.

## Exploration and show stoppers

One detail worth remembering is that the four identical order lines in the generated data are still four stored rows. Removing duplicates would change the revenue. Another is that SQLite accepts some non-aggregate aliases in `WHERE`, even though an aggregate condition belongs after grouping in `HAVING`.

My next experiment would be to compare several date ranges and see when SQLite changes its plan. I would also like to compare an ordinary date index with an expression index for `date(ordered_on)`. The current measurements describe this dataset and environment; they are not a guarantee for every database.

## Interaction with peers and instructors

For the next pod discussion, I want to compare the same query on different SQLite versions and ask why the plans or timings differ. The slower indexed revenue report is a useful example to bring because it challenges the assumption that adding an index always improves performance. I would also use the covering-index example to explain why requesting one extra column can require a table lookup.

## How did you verify AI suggestions?

The checks focus on correctness before speed. The report totals are compared with an independent Python calculation using integer cents. A small test dataset checks the year boundaries, repeated customers, duplicate lines, and customers without qualifying orders. The late-order rewrites must also return the same results.

For the index suggestions, the evidence includes before-and-after plans, five timing samples per condition, and result comparisons. The injection checks cover both a malicious payload and a legitimate name containing an apostrophe. My rule to remember is to test a suggestion against examples that could prove it wrong, rather than accepting a result because it looks reasonable.

## Help and extra work

The course examples, SQLite plan documentation, and Python parameter-binding documentation provide useful references for understanding the results. Keeping the scripts and raw outputs together makes each conclusion easier to check again.

The optional task adds correlated-subquery and window-function versions of the late-order report. For this particular report, I prefer the grouped query because it expresses the required result most directly. The alternatives are still useful for understanding when another query form might be appropriate.
