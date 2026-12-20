# Step 3 · Station report and index measurement

The station report groups the operations of one selected shift. It counts finished operations, parts still waiting, and parts in process at the cutoff. Average waiting includes the time already spent in the queue by parts still waiting. The query clips stops to the shift, counts overlapping stop time once, and aggregates downtime separately before joining it to the operation totals.

The seed 42 pilot reported **226 parts waiting at machining**, an **84.59 minute** average wait at that station and **14 minutes** of recorded machining downtime. The separate output summary showed **293 accepted of 600**. A hand-calculated fixture returned one finished operation, one waiting, one in progress, 30 seconds of average waiting, and 38 seconds of downtime after merging overlapping intervals. A second shift and records at or past the cutoff checked that unrelated operations stayed outside the result.

## Measured index effect

The benchmark built **64 synthetic shifts and 144,033 operations** in SQLite 3.53.1. It copied the database, added `ix_part_shift` on `part(shift_id)` to one copy, and ran `ANALYZE` for both. After warming both, it alternated which database ran first across nine runs of 24 shift queries. The times include executing the station query and fetching all rows. Generation, index creation, and output formatting are outside the timer.

| Condition | Plan for finding parts in the selected shift | Median per query | Range per query |
| --- | --- | ---: | ---: |
| Baseline | `SCAN p` | 9.905 ms | 9.183–10.824 ms |
| With shift index | `SEARCH p USING COVERING INDEX ix_part_shift (shift_id=?)` | 5.019 ms | 4.515–5.468 ms |

Baseline samples in ms: 10.824, 9.183, 9.420, 10.056, 9.543, 9.422, 10.157, 9.905, 9.939.

Indexed samples in ms: 4.869, 5.031, 4.916, 5.468, 4.515, 5.111, 5.163, 4.980, 5.019.

All **216 corresponding timed query results** matched. The median fell by about **49%**. The copy with the index occupied **626,688 more bytes**. This measures the station breakdown for one shift in the synthetic history. It excludes the separate accepted-output query and does not measure write overhead. The benchmark uses disposable files. The demonstration database does not install the candidate index automatically.

From the portfolio root, run `python -X utf8 FinalProject/pilot/benchmark.py` to print the full plans and fresh timings. [Station SQL](station-report.sql) · [Benchmark script](benchmark.py).
