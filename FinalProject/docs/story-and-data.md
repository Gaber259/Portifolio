# A new contract on an existing production line

All company details, people, targets, and measurements in this case study are fictional. The idea is inspired by Mahmoud's AKL internship; no AKL production records are used.

## Project story

RheinWerk Components, a fictional manufacturer, wins a contract to produce a new aluminium housing for an industrial equipment customer. Management wants to use an existing production line rather than buy an entire new one. The line already handles a similar product, but the new housing requires a different drilling pattern, more careful positioning, and a tighter inspection tolerance.

Maya, the production supervisor, must establish whether the line can reliably deliver 600 accepted housings per shift. Each shift provides 450 minutes of planned production time after scheduled breaks. The line therefore needs to deliver an accepted housing every 45 seconds on average.

During pilot production, completed output falls below the target. Unfinished parts accumulate between stations, some operators wait for incoming work, and stops interrupt the flow. The symptoms show that the line is not yet meeting the contract; they do not establish whether the cause is machining time, a fixture change, material supply, equipment faults, or quality losses.

Maya asks Samir, the line operator, to record when each part arrives, starts processing, and finishes at every station. Stops are recorded separately with their duration and reason. Inspection records show whether each part passes or fails. Jonas, the planner, supplies the production target and shift calendar, while Lena, the maintenance technician, records corrective actions.

The application combines these records to show waiting, station processing times, downtime, and accepted output. Maya can identify the strongest bottleneck evidence and assign an investigation or improvement action. The team then compares the same new product before and after a simulated change under matched demand and shift conditions. Success means more accepted output and less waiting without increasing defects or merely moving the bottleneck elsewhere.

**Main question:** What prevents the existing line from producing the new product at the required rate, and which tested change most improves accepted output?

**First query:** For a selected scenario and shift, show each station's completed operations, processing time, waiting, and downtime alongside the line's accepted output and target.

## Proposed line and numerical example

Preparation → machining → assembly → inspection → packing.

An illustrative scenario can give machining a 75-second uninterrupted cycle for the new product. A single machine processing one part at a time could then handle at most `450 × 60 / 75 = 360` parts during the production window, even before stops or rejected units. That would be insufficient for the 600-good-unit target. This is a deliberately chosen simulation parameter, not a measured finding or a promise about which cause the analysis will identify in every scenario.

Possible interventions include improving the positioning fixture, reducing setup interruptions, or changing material replenishment. Each intervention changes one documented factor first. The app records a human decision; it does not automatically control machines.

## Data types and proposed tables

Use SQLite `STRICT` tables with `INTEGER` for counts and sequence numbers, `REAL` for physical measurements, and `TEXT` for identifiers, names, states, and timestamps. Store timestamps consistently as UTC strings such as `2026-11-01T06:00:00Z`; display local shift times in Europe/Berlin. Validate timestamps during ingestion. SQLite does not have a dedicated datetime storage class. [SQLite type documentation](https://www.sqlite.org/datatype3.html).

Each row in `operation` represents one part visiting one station. Downtime events and shift targets belong in separate tables so they are not counted once for every affected part.

| Table | Main fields and SQLite types | Purpose |
| --- | --- | --- |
| `product` | `product_id TEXT` primary key; `name TEXT`; `revision TEXT`; `target_dimension_mm REAL`; `tolerance_mm REAL` | Identify the product and its inspection specification. |
| `production_order` | `order_id TEXT` primary key; `product_id TEXT` foreign key; `customer_name TEXT`; `quantity_required INTEGER`; `due_at TEXT` | Record the fictional contract and required accepted quantity. |
| `scenario` | `scenario_id TEXT` primary key; `name TEXT`; `seed INTEGER`; `baseline_scenario_id TEXT` optional foreign key; `changed_factor TEXT` | Separate trials, preserve the generator seed, and identify paired comparisons. |
| `station` | `station_id TEXT` primary key; `name TEXT`; `sequence_no INTEGER` | Describe the five stations and their order. |
| `shift` | `shift_id TEXT` primary key; `scenario_id TEXT` foreign key; `order_id TEXT` foreign key; `starts_at TEXT`; `ends_at TEXT`; `planned_production_s INTEGER`; `target_good_units INTEGER` | Define the observation window and target once per shift. |
| `part` | `part_id TEXT` primary key; `scenario_id TEXT` foreign key; `order_id TEXT` foreign key; `released_at TEXT`; `quality_result TEXT`; `measured_dimension_mm REAL` optional | Track an individual housing, with `pending`, `pass`, or `fail` quality. |
| `operation` | `operation_id TEXT` primary key; `part_id TEXT` foreign key; `station_id TEXT` foreign key; `arrived_at TEXT`; `started_at TEXT` optional; `finished_at TEXT` optional | Record queues and work in progress, including parts not completed by the observation cutoff. |
| `downtime_event` | `event_id TEXT` primary key; `scenario_id TEXT` foreign key; `station_id TEXT` foreign key; `starts_at TEXT`; `ends_at TEXT`; `reason_code TEXT` | Record machine stops once, with controlled reasons such as fixture adjustment or material shortage. |
| `improvement_action` | `action_id TEXT` primary key; `station_id TEXT` foreign key; `baseline_scenario_id TEXT` foreign key; `trial_scenario_id TEXT` optional foreign key; `description TEXT`; `owner TEXT`; `status TEXT`; `created_at TEXT` | Track the action, its owner, state, and corresponding comparison. |
| `action_history` | `history_id INTEGER` primary key; `action_id TEXT` foreign key; `old_status TEXT`; `new_status TEXT`; `changed_at TEXT` | Keep an audit record of action-state changes using a trigger. |

IDs generated for parts and operations include their scenario identity so separate trials cannot overwrite each other. The first version uses one product per order, one active order per shift, one machine per station, and one visit to each station; failed parts are rejected rather than reworked. The product table can hold the existing product as context, but before/after intervention comparisons use the same new product.

## Measurements derived from the records

| Metric | Definition |
| --- | --- |
| Waiting time | Start minus arrival for started operations; report ongoing waits separately up to the observation cutoff. |
| Operation elapsed time | Finish minus start. Label it as elapsed time: it can include an overlapping stop. |
| Net processing time | Elapsed time minus the union of overlapping stop and non-working intervals; do not subtract the same interval twice. |
| Queue length | Parts that have arrived but have not started at each sampled time; exclude planned non-working periods when calculating production-window averages. |
| Accepted output | Distinct passing parts that finish packing inside the shift window. |
| Target attainment | Accepted output divided by the shift target. |
| Inspection failure rate | Failed parts divided by inspected parts; pending inspections are excluded. |
| Downtime | Union of station-stop intervals clipped to the selected scenario's production window. |

Store source events and derive these metrics consistently instead of generating unrelated durations and totals. Shift membership is determined from event timestamps; unfinished parts carry into later windows and must not disappear from the analysis.

## Integrity and generation rules

- Required IDs reference existing records; targets and quantities are positive; tolerances are nonnegative.
- Arrival precedes start and start precedes finish. A missing start means waiting; a missing finish with a start means in progress. Reject a finish without a start.
- A part cannot start a later station before finishing the preceding station. The generator and validation enforce one-machine capacity and prevent overlapping operations at a station.
- Inspection measurements are absent while pending and are required when quality is decided. The recorded result must agree with the fictional product specification.
- Stop intervals are valid and coded; planned breaks are generated from the documented shift calendar and are not also counted as unplanned downtime.
- Action states follow reported → assigned → in_progress → completed → reviewed. The database validates states and records changes.
- Re-running the generator with the same seed and configuration produces the same logical records. Re-importing those files must not duplicate them.

This is a proposed data contract, not an implemented schema or a generated dataset. The next implementation step is one complete simulated shift flowing through generation, ingestion, the first query, and a small interface, followed by expansion to the benchmark dataset.
