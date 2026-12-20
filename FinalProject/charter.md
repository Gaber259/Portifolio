# Production Line Bottleneck Tracker

> Original planning document. See the [six-member team and portfolios](docs/team.md) and the [shared RheinWerk project](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project) for the final assignments and implementation.

## 1. Story and purpose

This project is inspired by a production-line bottleneck encountered during an AKL internship. No company records are available. The factory, people, station details, and measurements below are fictional assumptions for a reproducible synthetic case study; they do not describe measured conditions at AKL.

RheinWerk Components, a fictional manufacturer, wins a contract for a new aluminium housing. Its existing line handles a similar product, but the new design needs a different drilling pattern, more precise positioning, and tighter inspection tolerances. Maya, the production supervisor, must determine whether the line can deliver 600 accepted units in 450 planned production minutes per shift: one accepted unit every 45 seconds on average. Pilot output falls below target, parts accumulate, and some downstream stations wait. These are scenario assumptions, not measured AKL results.

**First query:** For the selected scenario and shift, show each station's completed operations, processing time, waiting, and downtime alongside the line's accepted output and target.

**Decision:** Choose the station and issue to investigate first, then assign a maintenance or process-improvement action. A long processing time alone is not enough to identify the limiting station; compare queues, completed units, downtime, and downstream waiting within the same shift and product mix.

## 2. Actors and business areas

| Fictional actor | Role | What they need |
| --- | --- | --- |
| Maya | Production supervisor | Locate the flow restriction and assign priorities. |
| Samir | Line operator | Record a stop, its reason, and when work resumed. |
| Lena | Maintenance technician | Track assigned actions and their completion. |
| Jonas | Production planner | Compare completed units with the shift target. |

The shared business areas are production, maintenance, and planning.

## 3. Workflows and states

1. **Production:** part released → waiting at a station → processing → next station → completed. Each part follows the declared station order.
2. **Maintenance:** issue reported → action assigned → in progress → completed → reviewed.
3. **Evaluation:** baseline scenario → intervention scenario generated → results compared → improvement accepted or investigated further.

## 4. Synthetic data

Use a fixed random seed and a documented generator for a five-station line: preparation, machining, assembly, inspection, and packing. These station names are proposed, not facts about the internship. Start with one product type and generate enough parts and shifts to produce at least 100,000 station-operation records for meaningful query and index experiments.

Record the part, station, shift, arrival time, processing start, processing finish, and associated downtime events. Derive queue wait from start minus arrival; do not generate contradictory waiting times independently. Model station capacity, shift boundaries, and stops so successive timestamps and production counts remain consistent.

Create three labelled scenarios: a balanced baseline, a line with one station that processes more slowly, and a line affected by recurring machine stops. Create intervention variants using the same demand and random inputs where practical. Any apparent improvement is evidence about the simulation, not proof of an improvement at AKL.

The proposed tables are `product`, `production_order`, `scenario`, `station`, `shift`, `part`, `operation`, `downtime_event`, `improvement_action`, and `action_history`. Stop reasons use controlled values. The [expanded story and data design](docs/story-and-data.md) defines the fields, types, metric definitions, and treatment of unfinished work. Raw inputs will be generated CSV files, with SQLite rebuilt by a repeatable loader; no final-project records have been generated yet.

## 5. Named queries

| Query | Decision supported |
| --- | --- |
| `station_queue_by_shift` | Where does unfinished work accumulate, and for how long? |
| `station_cycle_times` | Which station has the slowest or most variable processing? |
| `downtime_by_reason` | Which recorded stop reason should maintenance address first? |
| `line_output_vs_target` | Is the line meeting the selected shift's target? |
| `downstream_waiting` | Are later stations waiting for parts from an upstream restriction? |
| `open_improvement_actions` | Who owns the next action, and what is its status? |
| `scenario_comparison` | How do throughput and waiting change under the simulated intervention? |

## 6. First end-to-end slice

Generate one labelled bottleneck scenario → ingest it twice without duplicate operations → query waiting and output by station → display the result in a small interface → create an improvement action for the selected station.

Use one local SQLite database. It provides the operational records and action tracking without requiring a server. A DuckDB/Parquet reporting copy is an optional later extension only if the measured workload justifies it. Include foreign keys, timestamp-order checks, parameterized queries, and an action-status audit trigger. Benchmark an index against the actual first query before claiming a performance benefit.

## 7. Scope boundary

The first version will not connect to AKL systems or machines, control equipment, use employee information, predict failures with machine learning, or claim that a simulated intervention fixes the real internship problem. It will analyse the generated records and support human decisions.

## 8. Team and next step

The current pod is Mahmoud Gaber (`Gaber259`), `LyonTadz`, and `mahmoudhussein21`, as listed in the portfolio. The merging pod is undecided. Proposed roles are recorded in [docs/team.md](docs/team.md); they still need the pod's agreement. [The requirements plan](docs/requirements.md) and [backlog](docs/backlog.md) map the story to course evidence and proposed internal dates. The next implementation step is the end-to-end slice, after the plan is reviewed.

Course references: [Final Project Studio](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-final-project-studio.md) and [project catalogue](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-project-catalogue.md).
