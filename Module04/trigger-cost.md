# Alarm-trigger cost — measured results

Run (UTC): 2026-11-11T20:03:05.405659+00:00. Python 3.14.8; SQLite 3.53.1.

Each sample inserts 10,000 identical input readings into a fresh on-disk database.
Half the readings exceed 2.0 mm/s, so the enabled trigger must insert 5,000 alarms.
Schema, unique index, foreign-key settings, and input are identical between conditions.
The audit trigger is absent in both cases to isolate the INSERT alarm trigger.

One warm-up per condition is excluded. Five samples are measured per condition,
alternating the order of each pair. Timing covers executemany and the transaction commit;
setup, connection opening, data generation, and verification are outside the timer.
Journal mode is DELETE and synchronous is FULL. Temporary database files are removed after closing.

| Condition | Median ms / 10,000 | Median microseconds / reading | Reading rows | Alarm rows |
| --- | ---: | ---: | ---: | ---: |
| without_alarm | 23.917 | 2.392 | 10,000 | 0 |
| with_alarm | 37.171 | 3.717 | 10,000 | 5,000 |

Observed with/without time ratio: **1.554x**; measured change: **+55.4%**.

The enabled case includes the metric lookup, condition evaluation, and writing alarm rows.
It is not a measurement of trigger dispatch alone. The overhead depends on how many alarms fire,
transaction size, storage, and machine load; these timings are not a universal cost estimate.

## Every measured sample (milliseconds)

- without_alarm: 23.424, 24.142, 23.810, 23.917, 23.945
- with_alarm: 37.753, 36.505, 36.351, 37.171, 39.076

All samples verified 10,000 unchanged readings and the expected alarm count.
[Raw samples and environment](trigger-cost.json) · [Benchmark script](bench.py)
