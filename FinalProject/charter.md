# Production Line Bottleneck Tracker

## 1. Story and purpose

This project is inspired by a production-line bottleneck encountered during an AKL internship. No company records are available. The factory, people, station details, and measurements below are fictional assumptions for a reproducible synthetic case study; they do not describe measured conditions at AKL.

Maya is the production supervisor at a fictional small manufacturing plant. Her line regularly finishes fewer units than planned, while unfinished parts accumulate between stations. She needs to identify where flow is restricted, assign a suitable action, and check whether the simulated line improves afterwards.

**First query:** Which station has the greatest sustained queue and lowest effective capacity during the selected shift, and which recorded delays help explain it?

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

The proposed tables are `station`, `shift`, `scenario`, `part`, `operation`, `downtime_event`, `reason_code`, and `improvement_action`. Raw inputs are generated CSV files; SQLite is rebuilt from them by a repeatable loader.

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
