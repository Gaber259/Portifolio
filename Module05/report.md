# Module 5 Report: Normalization and Denormalization Trade-offs

**Mahmoud Gaber · HSBI Databases Portfolio · 11 November 2026**

## Introduction

Module 5 investigated how schema design affects correctness, query performance, update work, and storage. The starting dataset contained 200,000 job-part rows, created from 20,000 jobs with ten parts each. It was decomposed into normalized tables and then copied into a denormalized reporting table so both designs could be compared using the same facts.

The practical question was whether a machine-health dashboard should query normalized tables directly or use a flattened report. The answer needed to consider the cost of maintaining copied data as well as the speed of reading it.

## Functional dependencies and anomalies

The model assumed that a job determines its machine, technician, and completion date; a machine determines its current site; and a part number determines its current catalog price. Under the assumption that a part occurs at most once per job, `(job_id, part_no)` is the candidate key for a job-part row.

The small example appeared to suggest that each machine had one technician. The larger fixture disproved this: all 50 machines had several technicians. This showed why a pattern in a few rows should not automatically become a business rule.

Three SQL experiments demonstrated the problems caused by mixing independent facts. A partial site update left contradictory locations for the same machine. Adding an unused part required an incomplete job-part row with missing job details. Deleting a job removed the last stored copy of one part and its price. [Dependency analysis and anomaly explanations](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module05/normalization-notes.md).

## Decomposition into third normal form

The flat relation already had scalar values, so it satisfied the basic first-normal-form requirement used in this exercise. Its main problems were partial and transitive dependencies. Job details depended only on the job component of the composite key, while price depended only on the part component. Separating these facts addressed second normal form. Moving site into a machine relation removed the transitive dependency from job to machine to site and produced the 3NF design.

| Relation | Rows |
| --- | ---: |
| Machine | 50 |
| Part | 10 |
| Job | 20,000 |
| Job-part association | 200,000 |
| Denormalized report | 200,000 |

There were ten parts because the generator's part loop ran only from 1 to 10, even though its expression used modulo 40. Foreign keys were enabled during loading. The reconstruction check compared all source attributes in both directions, confirmed unique source keys, and found no missing or extra tuples. Contradictory job facts were also tested and correctly rejected by the decomposition. [Reconstruction evidence](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module05/normalization-results.txt).

## Read performance

Both dashboard queries returned 350 groups with a total cost of 722,610.00. A separate Python calculation confirmed the result. The report used the fixed cutoff 1 March 2026, not a rolling last-90-days window, and summed current catalog prices rather than historical prices at the time of each job.

Each query received an untimed warm-up followed by five measured runs in alternating order. The results were:

| Paired experiment | Normalized median | Report median |
| --- | ---: | ---: |
| Report with machine index | 87.801 ms | 105.161 ms |
| Report without machine index | 106.052 ms | 78.793 ms |

The initial report was slower despite reading one table. Its plan walked the whole machine index and fetched report rows. Removing the index changed this to a direct table scan and improved the read time. The different normalized medians between pairs also show why timing variation should not be confused with a schema change. [Measurements and method](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module05/benchmark-results.md).

## Update cost, storage, and freshness

Changing one machine's site touched one normalized row but 4,000 report rows. With the report index present, the committed updates took medians of 5.234 ms and 34.736 ms respectively. The row-count difference is especially important because it grows with the number of duplicated facts.

The normalized tables occupied 3,976 KiB before indexes, compared with 10,832 KiB for the report table. Including indexes, the totals were 7,976 KiB and 13,752 KiB. These are object-level measurements; they exclude the original flat staging table and free pages. Keeping a report alongside the normalized source adds storage rather than replacing the source.

A site change also demonstrated staleness: the normalized answer changed immediately, while all 4,000 report copies retained the previous site. The refresh routine rebuilt the report and updated its successful-refresh timestamp in one transaction. A deliberately failed rebuild rolled back the preceding deletion and preserved the old report and timestamp. [Refresh proof](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module05/refresh-results.txt).

## Optional experiments and recommendation

Adding vendor and site dimensions produced a six-table comparison with 3,500 result groups. The normalized query took 139.186 ms, while the wider report took 125.815 ms. This experiment changed row width and grouping as well as join work, so it cannot isolate join count alone.

DuckDB 2.0.0 returned the base normalized result in 11.847 ms and the denormalized result in 6.100 ms using one thread. Export and import were outside the timer. The comparison shows that the database engine can change the design trade-off, but does not remove the cost of feeding and maintaining an analytical copy.

For the current dashboard, which runs once every 30 seconds, the recommendation is to retain the normalized source and query it directly. Rebuilding the unindexed report took a median 274.634 ms, which exceeds the measured saving from one report read. A cache may become worthwhile with more readers, provided its refresh cost, freshness limit, and failure behavior are included in the decision. [Recommendation memo](https://github.com/Gaber259/Portifolio/blob/cfa532a1f05615bbb13779785a09588191bb7561/Module05/recommendation.md).

## Conclusion

Module 5 showed that normalization protects independent facts, while denormalization exchanges extra storage and maintenance for a possible read advantage. All 37 verification checks passed, and the benchmark queries preserved the expected results. The strongest design decision comes from measuring the complete workload, including updates and refreshes, rather than assuming that fewer joins always mean a better system.
