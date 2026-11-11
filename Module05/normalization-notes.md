# Module 5 — normalization notes

## References and model assumptions

The starting point is the [course's five-row extract and generator](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/05-normalization-vs-denormalization.md). [flat5.sql](flat5.sql) preserves that extract, while [setup.sql](setup.sql) builds the larger fixture. The model assumes one machine, one technician, and one completion date per job, one current site per machine, and one current catalog price per part. These are the chosen business rules; five example rows alone cannot prove them.

## Round 1 — functional dependencies

| Dependency | Status | Reason |
| --- | --- | --- |
| `job_id → machine_id, technician` | Domain assumption | A job has one assigned machine and technician. |
| `job_id → done_on` | Domain assumption for the larger schema | A job has one completion date; the five-row extract has no date column. |
| `machine_id → site` | Domain assumption | The relation stores the machine's current site. |
| `part_no → part_price` | Domain assumption | The relation stores one current catalog price per part. |
| `(job_id, part_no) → all columns` | Candidate key under those assumptions | A part occurs at most once per job in this model. |
| `machine_id → technician` | Observed only in the five rows | Rejected by the larger fixture: all 50 machines have several technicians. |
| `technician → machine_id` | Observed only in the five rows | Rejected by the larger fixture: all seven technicians work on several machines. |
| `part_price → part_no` | Observed coincidence | Different parts may share a price; a catalog insert proves that the schema permits this. |
| Constant site `Gütersloh` | Sample coincidence | It says nothing about all future machines or sites. |

The pair `(job_id, part_no)` determines every attribute through these dependencies. It is minimal: removing `job_id` loses the job's machine, technician, and date, while removing `part_no` loses the part identity and price. Neither column alone is unique in the five-row extract. A real system allowing repeated lines for the same part would instead need a line identifier or quantity policy.

### FD cross-check prompt

> Given flat5(job_id, machine_id, site, technician, part_no, part_price) with rows (1, cnc-01, Gütersloh, tech-0, P-0001, 6.00), (1, cnc-01, Gütersloh, tech-0, P-0002, 7.00), (2, cnc-02, Gütersloh, tech-1, P-0001, 6.00), (2, cnc-02, Gütersloh, tech-1, P-0003, 8.50), and (3, cnc-01, Gütersloh, tech-0, P-0003, 8.50), list candidate functional dependencies. Distinguish sample patterns from business rules that require confirmation.

The candidate list contains `job_id → machine_id, technician`, `machine_id → site`, and `part_no → part_price`, along with the apparent sample patterns `machine_id → technician` and `technician → machine_id`. The working model accepts the first three as explicit domain assumptions, not as facts proved by the sample. It excludes the last two; the larger fixture disproves them. The catalog also accepts a second part priced at 12.00, disproving the idea that a price identifies a part.

Evidence: [two ER sketches](er-sketches.md) · [executed FD and reconstruction checks](normalization-results.txt).

## Round 2 — anomalies

Each statement in [anomalies.sql](anomalies.sql) runs against its own fresh copy of the five-row table.

- **Update:** changing only job 1's P-0001 row moves one copy of `cnc-01` to Bielefeld and leaves other copies in Gütersloh. The correct machine-wide update touches three rows. A two-connection example then shows how a later partial application edit can reintroduce disagreement.
- **Insert:** P-0099 can be added without inventing a job only by storing NULL job and machine fields in this permissive flat table. The statement succeeds, but the result is an incomplete job-part row. In 3NF, the independent part table accepts an unused part directly.
- **Delete:** deleting job 1 also removes the only copy of P-0002 and its price 7.00. Deleting a job's links in the normalized model leaves the catalog intact.

SQLite serializes writers; the two-connection result is an application-level partial update, not simultaneous unprotected writes. Two complete machine-wide updates would leave the last committed site on every matching row. Transaction boundaries and journal mode determine blocking and visibility. [SQLite isolation](https://www.sqlite.org/isolation.html).

Evidence: [actual statements, row counts, and broken rows](anomaly-results.txt).

## Round 3 — 1NF, 2NF, and 3NF

**1NF:** the provided flat relation already has scalar values and one row per job/part combination. It has no comma-separated part list. A price stored as TEXT is a typing problem, not by itself a violation of first normal form.

**2NF:** on the composite job/part key, job details depend only on `job_id`, while price depends only on `part_no`. Splitting out `job(job_id, machine_id, site, technician, done_on)` and `part(part_no, part_price)` removes those partial dependencies from `job_part(job_id, part_no)`. A job relation with a single-column key can be in 2NF while still carrying redundant site data.

**3NF:** `job_id → machine_id → site` is a transitive dependency. Moving site into `machine(machine_id, site)` removes that duplication from the job relation. A separate technician table is not required here because there are no other technician attributes; adding names or contact details could introduce further dependencies.

The [3NF DDL](normalize.sql) adds explicit NOT NULL to text and junction keys, because SQLite's ordinary rowid-table primary-key rules otherwise have NULL exceptions. Foreign keys are enabled before loading. The [preflight checks](lab.py) reject contradictory job/machine/price facts, duplicate source keys, missing values, and malformed price text before CAST can silently turn bad text into zero.

`SELECT DISTINCT` is not a conflict-resolution rule: if job 1 has two different technicians, both rows survive DISTINCT and its primary key rejects the load. The migration is transactional, and the test proves that no partial normalized tables survive that failure.

Counts are 50 machines, 10 parts, 20,000 jobs, and 200,000 associations. `k` only takes values 1 through 10, so `(k % 40) + 1` produces part numbers 2 through 11, not 40 different parts. Both directions of a full-row EXCEPT comparison return zero, and source key uniqueness plus equal row counts rules out duplicate-loss hiding behind a set comparison.

## Rounds 4–5 — what is being measured

The dashboard groups by machine, site, and technician and sums current catalog prices. It models one use of each listed part, with no quantity or historical price-at-use. The cutoff is the fixed date 2026-03-01; it is not automatically the story's rolling “last 90 days.” A boundary fixture proves that a later April 1 row would also be included because the SQL has no upper date bound.

The normalized plan scans the 200,000 association rows and performs indexed lookups into jobs, machines, and parts. The initial report plan scans the machine index and fetches report rows; dropping the index changes this to a direct table scan. A GROUP BY temporary B-tree remains. [Raw plans](query-plans.txt).

Storage measures allocated object pages with dbstat, separating table pages from indexes. The original flat staging table is excluded from the design totals; keeping an operational 3NF source and a report would consume both sets of storage, not replace one with the other. Free pages and whole-file size are different measures. [SQLite dbstat](https://www.sqlite.org/dbstat.html).

A star schema normally keeps keys and measures in a fact table and descriptive attributes in dimensions. It is not synonymous with copying every description onto every fact row. The fully flattened report here is further along the denormalization spectrum.

## Round 6 — staleness

An update to `machine.site` changes the normalized answer but leaves the copied report unchanged. [refresh_report.py](refresh_report.py) obtains a write transaction, replaces the report from current normalized data, checks row counts, updates the refresh timestamp, and commits together. A simulated insertion failure proves that the preceding DELETE is rolled back and the previous report and metadata survive. The routine preserves the existing report index and maintains only the main report, not the optional wide experiment table.

This is a reusable refresh command, not an installed background schedule. Its write lock and refresh cost must be included before introducing a periodically rebuilt cache. [Refresh evidence](refresh-results.txt) · [Recommendation](recommendation.md).

## Round 7 — curiosities and gate questions

| Curiosity | Source and finding |
| --- | --- |
| `CROSS JOIN` creates a large fixture from two small sequences | [setup.sql](setup.sql): 20,000 × 10 = 200,000. |
| Formatting a price makes it TEXT | [setup.sql](setup.sql): `printf('%.2f', ...)`; the loader checks values before conversion. |
| A declared modulo of 40 gives only 10 parts | Generator bounds, rather than the modulus alone, control the actual cardinality. |
| An index can hurt a full report | [query-plans.txt](query-plans.txt): full index walk plus row fetching versus a direct scan. |
| DISTINCT can reveal a wrong model | [normalization-results.txt](normalization-results.txt): conflicting job technicians fail the primary key. |
| Reporting tables can be internally consistent but stale | [refresh-results.txt](refresh-results.txt): all copied sites agree on the old location until refresh. |
| A faster read can lose once refresh cost is counted | [benchmark-results.md](benchmark-results.md): the whole reporting path has maintenance work. |
| More joins do not isolate only join cost | The optional experiment also widens rows and changes grouping from 350 to 3,500 rows. |

For the next gate discussion, the artifacts are ready to show: the diagrams, three anomaly statements, row counts, plans, write/storage figures, and recommendation. Useful questions are which duplicated attribute moved, why there are 10 parts, why the report index can be slower, and when a cache would justify its refresh cost. The peer gate and curiosity exchange can be recorded after that discussion.
