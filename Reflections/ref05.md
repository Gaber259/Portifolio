# Reflection 5 — Choosing a design with measurements

## Take-away

My main takeaway is that normalization and denormalization solve different problems. Normalization gives each fact a clear place to live, so changing a machine's site does not require finding thousands of copied values. Denormalization can make a report faster, but the duplicated data then needs a reliable way to stay current.

I also want to remember that functional dependencies come from the meaning of the data. Five rows can suggest a pattern without proving a business rule. The small extract makes it look as though a machine has one technician, but the larger dataset shows several technicians working on each machine.

## What was good?

The anomaly examples connect the normal forms to concrete mistakes. A partial site update leaves contradictory locations, an unused part needs an incomplete row in the flat table, and deleting the last job for a part can remove its price. The separate machine and part tables make the purpose of the decomposition much easier to explain.

The full reconstruction check is also useful. Equal row counts alone are not enough; comparing every source attribute and checking key uniqueness gives stronger evidence that the decomposition preserved the facts.

## What was difficult?

The most challenging distinction is between partial and transitive dependencies. Job details depend on only the job part of the composite key, while the site depends on the machine identified by that job. Separating those two steps makes the difference between 2NF and 3NF clearer.

The benchmark also needs careful interpretation. A one-table report is not automatically quicker: its machine index caused a full index walk followed by row lookups, and removing it improved the measured read. That makes the plan as important as the timing.

## Exploration and show stoppers

The generator is worth reading closely. Its modulo expression mentions 40, but the part loop runs only 10 times, so there are 10 parts. The fixed date cutoff is another detail that changes the meaning of the report: it is not a rolling 90-day window simply because the story describes one.

The optional DuckDB comparison shows that the engine can change the trade-off as well as the schema. Its normalized query is already fast for this dataset. I would next compare a larger dataset, more concurrent readers, and the cost of keeping an analytical copy fresh before choosing a different reporting architecture.

## Interaction with peers and instructors

For the next gate discussion, I want to explain which facts move between the two diagrams and ask someone to challenge the assumed dependencies. I would also compare plans and SQLite versions before comparing timings. The most useful question for the recommendation is what changes if the dashboard has many readers or needs completely current data.

## How did you verify AI suggestions?

The dependency checks use both the small example and the larger generated data, which exposes patterns that do not hold beyond the sample. The dashboard results are compared with an independent calculation, and a smaller fixture tests the date boundary, later dates, equal-priced parts, and jobs without parts.

The performance checks warm both queries and alternate repeated measurements. Update tests record rows changed as well as elapsed time, while storage separates table pages from indexes. The refresh test deliberately fails halfway through a rebuild to check that the previous report and its timestamp remain intact.

## Help and extra work

The course examples, SQLite's plan and storage documentation, and the saved query outputs provide useful references for checking the design. The optional wider schema and DuckDB comparison add another perspective without changing the original experiment.

My preference for the current low-frequency dashboard is to keep the live normalized query. The faster unindexed report saves some read time, but a full refresh costs more than that saving for one request. If the workload changes, the same measurements provide a starting point for deciding whether a maintained reporting cache is worthwhile.
