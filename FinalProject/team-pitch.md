# Production Line Bottleneck Tracker

> Original planning document. See the [six-member team and portfolios](docs/team.md) and the [shared RheinWerk project](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project) for the final assignments and implementation.

Team proposal | Mahmoud Gaber | 26 November 2026

**A new contract. An existing production line. A decision supported by data.**

## The story

A fictional manufacturer wins a contract to produce a new aluminium housing for an industrial equipment customer. Management wants to use its existing line, but the new product needs a different drilling pattern, more precise positioning, and tighter inspection tolerances.

Maya, the production supervisor, must deliver **600 accepted units per shift**, with **450 minutes of planned production time**. That requires one accepted unit every **45 seconds on average**. During pilot production, output falls short: unfinished parts build up, later stations wait, and production stops interrupt the flow. The team needs evidence before deciding what to change.

The idea is inspired by my AKL internship. **All company details, targets, and project records will be fictional and clearly labelled synthetic.** We have no actual AKL production data.

## The decision we support

**What prevents the existing line from meeting the new contract, and which tested change improves accepted output?**

The line has five stations: **preparation, machining, assembly, inspection, and packing**. We compare queues, processing times, stops, and quality losses instead of assuming that the longest processing time explains every delay.

For illustration, a single machining station needing 75 seconds per part could process at most **360 parts in 450 minutes**, before stops or rejects. This is an example simulation setting, not a measured result.

## What our application would do

1. Show waiting, processing time, downtime, and completed work by station and shift.
2. Compare accepted line output with the production target and flag likely restrictions.
3. Let a supervisor assign an action, such as a fixture investigation or material-supply adjustment.
4. Compare the original and improved simulated process using matched demand and shift conditions.

Success means higher accepted output and less waiting without increasing defects or simply moving the restriction elsewhere. The tool supports a human decision; it does not control equipment.

## The data we would generate

| Data group | Examples | SQLite types |
| --- | --- | --- |
| Orders and products | Product ID, specification, required quantity | TEXT, REAL, INTEGER |
| Production events | Part, station, arrival/start/finish timestamps | TEXT |
| Shift targets | Available production seconds, target units | INTEGER |
| Stops and quality | Stop reason, duration endpoints, pass/fail, measured dimension | TEXT, REAL |
| Scenarios and actions | Random seed, changed factor, owner, action status | INTEGER, TEXT |

Times use a consistent UTC format. Waiting and processing durations are derived from events. A fixed-seed generator makes the records reproducible; unfinished work remains visible. Start with one shift, then scale to **at least 100,000 operation records** for performance experiments.

<!-- PAGE BREAK -->

## A manageable first version

Build one complete path: **generate CSV logs → load SQLite → answer the station/shift query → display the result → record an improvement action**. Then add a paired intervention scenario. The first version uses one new product, one machine per station, and no rework loops.

| Tool | Job |
| --- | --- |
| Python | Generate consistent records, validate/import CSVs, run checks, and provide a small CLI. |
| SQLite and SQL | Store related records, enforce rules, answer queries, and audit action changes. |
| GitHub | Keep code, documentation, task ownership, and reproducible evidence together. |
| DuckDB / Parquet | Optional later reporting extension if measurements justify it. |

We will not need real machines, company-system access, a cloud deployment, or machine learning. A simple CLI is enough for the first demonstration.

## How it meets the course requirements

- **Schema:** related tables for products/orders, scenarios, stations/shifts, parts/operations, stops, and actions/history.
- **Ingestion:** regenerate inputs and load them twice without duplicate records.
- **Performance:** show an index's effect using before/after query plans and repeated timings.
- **Security:** parameterize external inputs and demonstrate an injection self-test.
- **Integrity:** enforce valid references and timestamp/state rules; audit action changes with a trigger.
- **Evaluation:** report data size, query performance, waiting, accepted output, and inspection failures.
- **Reliability and interface:** handle bad or missing records clearly and demonstrate recovery through a usable interface.

The catalogue includes generated-data examples, but the syllabus uses “actual data” for ingestion. We should confirm synthetic-only acceptance with the instructor. This proposal does not claim that requirement is already satisfied.

## Team split and demonstration

Proposed work streams are **data and ingestion**, **schema/queries and proof**, and **interface, recovery, and demo**. Our current pod can start planning these; names, responsibilities, and dates should be agreed after the merging pod is selected. Every member should own a visible, testable contribution.

The live demo would rebuild the data, repeat the import, show the bottleneck evidence, assign an action, and compare the simulated intervention. We would also show one rejected invalid record and the index evidence. Conclusions would apply to our simulation, not to AKL's actual line.

## What I am asking the team to agree

Choose this story, agree the first scenario and scope, confirm the data-source requirement, and divide the work. The immediate next deliverable is a small working end-to-end version before expanding the dataset or interface.

**Short verbal pitch:** “My idea comes from a bottleneck problem I encountered during my AKL internship. We would simulate a company introducing a new product on an existing line, then use a database to explain why it misses its target. Our app would show the delays, track an improvement action, and compare the simulated result. It gives us a practical story and clear evidence for the database course.”

Course references: [Final Project Studio](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-final-project-studio.md) · [Syllabus requirements](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/syllabus.md#final-project-requirements-5-points).
