# Final project progress and decision record

> Original planning document. See the [six-member team and portfolios](team.md) and the [shared RheinWerk project](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project) for the final assignments and implementation.

Last updated: **26 November 2026**. This log records completed artifacts separately from proposed implementation work.

## Current position

The story, scope, requirements map, backlog, proposed team responsibilities, data design, and team pitch are written. **The final-project generator, dataset, database schema, loader, queries, interface, and benchmarks have not been implemented.** No simulated improvement has been measured. Module 5/6 benchmark results are separate coursework and are not evidence for this project's performance.

| Studio step | Actual progress | Evidence |
| --- | --- | --- |
| 1 — Find the story | Drafted and refined around a new product contract on an existing line. Team discussion remains pending. | [Charter](../charter.md), [expanded story](story-and-data.md) |
| 2 — Map the evidence | Seven requirements, 18 work packages of at most four estimated hours, and proposed assignments/dates prepared. | [Requirements](requirements.md), [backlog](backlog.md), [team](team.md) |
| 3 — Build the vertical slice | Not started. | No implementation evidence yet. |
| 4 — Prove and harden | Planned; no project tests or benchmark results yet. | Future integrity, security, index, evaluation, and AI-log evidence. |
| 5 — Rehearse and present | Pitch document ready; presentation, rehearsal, and fallback recording have not occurred. | [Pitch PDF](../team-pitch.pdf), [editable pitch](../team-pitch.md) |

## Decisions and changes on 26 November

1. **Starting point:** the project is inspired by Mahmoud's AKL internship bottleneck. There are no company records. The project uses fictional people, products, targets, and synthetic records.
2. **Story refinement:** the initial general bottleneck story became a new customer contract that requires a different product on an existing line. The scenario target is 600 accepted units in 450 planned production minutes; the implied 45-second output interval is an illustrative requirement, not a measured cycle time.
3. **Decision supported:** identify evidence of restricted flow, assign an improvement action, and compare a controlled intervention with its baseline. Use accepted output, waiting, stops, and defects together.
4. **Scope:** five stations, one new product in the first slice, one machine per station, and no rework loops. SQLite is the initial store; DuckDB/Parquet is optional if later measurements justify it.
5. **Data design:** the refined ten-table proposal adds products and orders to represent the contract and action history to support auditing. Timestamp and metric rules preserve unfinished work and avoid counting a station stop once per affected part.
6. **Team:** the current pod is Mahmoud Gaber (`Gaber259`), `LyonTadz`, and `mahmoudhussein21`. The merging pod has not been chosen. Proposed assignments do not establish teammates' agreement or contributions.
7. **Planning:** the seven course criteria are mapped to proposed evidence. The 18 backlog items have one proposed owner, an acceptance line, and dependencies. Dates remain internal proposals; no official submission/demo date is known.
8. **Pitch:** prepared a two-page PDF and editable text with the problem, data, tools, first version, course fit, team work streams, and a short verbal pitch.

## Verification completed so far

- Checked that the requirements map contains all seven criteria and the backlog contains 18 items with valid proposed owners, estimates no greater than four hours, and consistent dependency dates.
- Verified the illustrative arithmetic: `450 × 60 / 600 = 45` seconds per accepted unit; a 75-second single-machine cycle permits at most 360 parts in that window before additional losses.
- Rendered and visually inspected both pages of the PDF pitch. These are document checks, not validation of a working production simulation.

## Open decisions

- Confirm whether synthetic-only logs satisfy assessed ingestion: the catalogue allows generated examples, while the syllabus uses actual-data wording. No instructor clarification has been received or sent on the team's behalf.
- Choose the merging pod, agree roles and delivery ownership, and confirm the official date.
- Select the implementation repository and agree the first scenario before building.
- Maintain actual contribution records and the required AI log as work proceeds; do not invent peer review, rejected suggestions, experiments, or outcomes.

## Next work

Start with the data contract and one complete simulated shift. Implement the schema and repeatable ingestion, answer the station/shift query, and expose the result in a small CLI. Then add action tracking, scale the dataset, and collect security, integrity, index, and scenario-comparison evidence. Backlog items remain planned until their acceptance lines are demonstrated.

Course sources: [Studio brief](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-final-project-studio.md), [syllabus](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/syllabus.md), and [catalogue](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-project-catalogue.md).
