# Production Line Bottleneck Tracker — backlog

> Original planning document. See the [six-member team and portfolios](team.md) and the [shared RheinWerk project](https://github.com/rheinwerk-dbs-team/rheinwerk-final-project) for the final assignments and implementation.

**Planning draft, 26 November 2026.** Every item is planned, has one proposed owner, and takes at most four hours of active work. Estimates exclude waiting for external answers. The current pod must agree ownership and dates; revise the allocation after the second pod joins. No task below is being reported as implemented.

Deliveries: **Plan** = agreed scope and evidence map; **Slice** = generated logs → SQLite → query → interface; **Action** = tracked improvement workflow; **Proof** = integrity, security, performance, and simulation checks; **Demo** = reproducible handover and presentation.

| ID | Delivery / requirement | Work package | Proposed owner | Effort | Target | Depends on | Acceptance line |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T-01 | Plan / R2 | Confirm the story and resolve synthetic-input acceptance with the instructor. | Gaber259 | 1 h | 27 Nov 2026 | — | Record the agreed scope and the response on generated data; R2 stays open until resolved. |
| T-02 | Plan / R1, R2, R6 | Define station order, calendar, fields, identifiers, and metric definitions. | Gaber259 | 2 h | 27 Nov 2026 | — | Data contract defines units, timestamp/timezone rules, queue waiting, downtime, completed output, and shift boundaries. |
| T-03 | Slice / R2 | Build a seeded generator for the first bottleneck scenario. | Gaber259 | 4 h | 30 Nov 2026 | T-02 | Repeated runs with the same seed produce the same logical records; at least 100,000 operations follow valid station and time order. |
| T-04 | Slice / R1 | Implement and document the SQLite schema. | LyonTadz | 3 h | 30 Nov 2026 | T-02 | A fresh database builds successfully; foreign keys reject an unknown station/part and required fields reject NULL. |
| T-05 | Slice / R2 | Implement the transactional CSV loader and replay check. | Gaber259 | 3 h | 1 Dec 2026 | T-03, T-04 | Importing twice preserves counts and full contents; a failed batch leaves no partial update. |
| T-06 | Slice / R3, R6 | Implement the headline station/shift queries. | LyonTadz | 3 h | 1 Dec 2026 | T-05 | Hand-calculated fixtures confirm waiting, completed units, and downtime; output exposes the known simulated restriction. |
| T-07 | Slice / R7 | Build the smallest usable CLI with bound input values. | mahmoudhussein21 | 4 h | 2 Dec 2026 | T-06 | A user selects a scenario/shift and sees a labelled station comparison without writing SQL. |
| T-08 | Slice / R1, R2, R7 | Run the first end-to-end demonstration. | mahmoudhussein21 | 2 h | 2 Dec 2026 | T-07 | From a fresh directory, generate logs, import them, repeat import, and display the headline answer; save commands and outputs. |
| T-09 | Action / R5 | Implement improvement actions, allowed states, and audit trigger. | LyonTadz | 4 h | 3 Dec 2026 | T-04 | An action can be assigned, progressed, completed, and reviewed; invalid states fail and valid changes create audit rows. |
| T-10 | Proof / R4 | Review input handling and run the injection self-test. | mahmoudhussein21 | 3 h | 3 Dec 2026 | T-07 | A disposable unsafe query demonstrates injection; the parameterized query treats the same text as a value, including legitimate apostrophes. |
| T-11 | Action / R5, R7 | Connect action tracking to the CLI and test recovery paths. | mahmoudhussein21 | 4 h | 4 Dec 2026 | T-09, T-10 | A user creates and updates an action; missing IDs and bad input produce clear messages; corrected data can be retried safely. |
| T-12 | Proof / R6 | Add baseline, downtime, and intervention scenarios. | Gaber259 | 4 h | 4 Dec 2026 | T-03 | Paired scenarios retain demand and random inputs, document the changed factor, and report completed units, work in progress, and waiting within the same window. |
| T-13 | Proof / R3 | Benchmark a candidate index on the headline query. | LyonTadz | 3 h | 7 Dec 2026 | T-06 | Save both plans, all measured samples, medians, row counts, and matching results; report honestly whether the index helped. |
| T-14 | Proof / R5, R6 | Assemble the evaluation and integrity evidence. | Gaber259 | 3 h | 8 Dec 2026 | T-08, T-11, T-12, T-13 | Evaluation contains timings, sizes, scenario assumptions, rejection/recovery evidence, and limits on interpreting synthetic results. |
| T-15 | Demo / R2, R7 | Write and test the three-command rebuild instructions. | mahmoudhussein21 | 2 h | 9 Dec 2026 | T-14 | A clean environment can generate, ingest, and open the interface using the documented commands; generated databases/data stay out of Git. |
| T-16 | Demo / R1–R7 | Draft the project report and contribution record. | Gaber259 | 3 h | 9 Dec 2026 | T-14 | Report uses the five required headings and links evidence; contribution claims name work actually done and are confirmed by the team. |
| T-17 | Proof / R1–R7 | Review traceability, the AI log, and remaining defects. | LyonTadz | 2 h | 10 Dec 2026 | T-15, T-16 | Every requirement has evidence; the AI log records actual suggestions, corrections/rejections, and verification without invented incidents. |
| T-18 | Demo / R1–R7 | Rehearse the live relay and record a fallback. | mahmoudhussein21 | 3 h | 11 Dec 2026 | T-17 | Demo covers story, live flow, index proof, injection defense, and integrity; every confirmed member presents their real contribution. |

T-01 is an assessment dependency: simulation and software work can proceed while clarification is pending, but the team must not mark R2 or the final readiness review complete without resolving it. The other dependency arrows identify implementation order; tasks with different owners can run in parallel.

Maintain `docs/ai-log.md` during implementation, not only at T-17. Use backlog IDs in approved commits, for example `T-05: add replay-safe CSV ingestion`. Commit or push only after Mahmoud's explicit approval. Backlog completion means that the acceptance line has evidence, not merely that a file exists.

The extra pod, official deadline, and agreed roles remain open. No extra pod member or contribution has been invented. See [requirements.md](requirements.md) and [team.md](team.md).

**Progress update, 26 November:** T-01 now has a refined new-contract story, but instructor clarification and team agreement remain open. T-02 has a [proposed field/type and metric design](story-and-data.md); this is preparatory documentation, not a completed generator or schema. Neither item is marked complete. The [progress record](progress.md) separates these drafts from implementation evidence.
