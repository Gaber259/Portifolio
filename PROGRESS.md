# Portfolio progress

Updated **2 December 2026**. This page records the current state; detailed evidence remains in each module.

| Area | Completed work | Remaining work |
| --- | --- | --- |
| Modules 1–2 | Existing practical artifacts and notes are linked from the [homepage](README.md). | The homepage still identifies missing personal answers and cardinality-count evidence; these modules were not re-audited in this update. |
| Module 3 | SQL verification, profiling, injection demonstration, algebra, reflection, and [standalone report](Module03/report.md). Coursework committed as `3e6e051`. | No new Module 3 implementation work in this update. |
| Module 4 | Integrity, ingestion, triggers, access-control demonstrations, 72 recorded checks, reflection, and [standalone report](Module04/report.md). Coursework committed as `bac5a7c`. | No new Module 4 implementation work in this update. |
| Module 5 | Normalization/denormalization, SQLite/DuckDB comparisons, 37 recorded checks, reflection, and [standalone report](Module05/report.md). Coursework committed as `cfa532a`. | No new Module 5 implementation work in this update. |
| Module 6a Task 1 | Built 2,000,000 history rows and exported the 200,000 original CSV rows; 11 checks. Commit `028634d`. | Generated data stays local. |
| Module 6a Task 2 | Created Parquet, compared all seven columns of 2,000,000 rows with SQLite, and recorded matching totals and file sizes. Commit `997fd46`. | Generated Parquet stays local. |
| Module 6a Task 3 | Benchmarked dashboard and monthly queries in both engines; every result matched an independent aggregation. Published as `37473fe`. [Measurements](Module06a/race-results.md). | No further Task 3 work pending. |
| Module 6a Task 4 | Captured plans, dominant operators, result hashes, and SELECT * evidence. Published as `32c7583`. [Explanation](Module06a/plan-notes.md). | No further Task 4 technical work pending. |
| Module 6a Task 5 | Repeated point inserts/lookups, controlled transaction policies, and executemany comparison. Published as `e3a4ca4`. [Results](Module06a/boundary-results.md). | No further Task 5 technical work pending. |
| Module 6a Task 6 | Seven-sentence recommendation with reporting and point-operation evidence, proposed refresh ownership, and stale-copy handling. Published as `ccf53f0`. [Memo](Module06a/memo.md). | No further Task 6 technical work pending. |
| Module 6a Task 7 | ZSTD compression, complete two-million-row comparison, refresh requirements, and [reflection](Reflections/ref06a.md). Published as `ac17d21`. | Core technical work complete. Optional intense-track pipeline and S1/S2 not selected; live pod discussion not recorded. |
| Module 6b Task 1 | SQLite two-writer fallback, three observations, stale read-modify-write comparison, rollback and reopen checks. Published as `8303083`. [Evidence](Module06b/README.md). | Shared-server experiment not performed; assignment fallback used. |
| Module 6b Task 2 | 1,000 JSON devices, identical 334-row query results, expression-index versus scan plans, and 13 checks. Published as `8a7041d`. [Evidence](Module06b/README.md#task-2--json-and-the-session-state-choice). | No further Task 2 technical work pending. |
| Module 6b key-value homework | 20,000 persisted values, three measured runs after warm-up, four timings, full reopen checks, and recorded dbm.sqlite3 backend. Published as `36131f8`. [Results](Module06b/kv-results.md). | No further benchmark work pending. |
| Module 6b Task 3 | Evidence-backed [decision record](Module06b/decision.md), only-one-engine answer, self-review, and ACID/BASE/CAP notes. Published as `a1a5156`. | Live pod defence and resulting peer-feedback record require the classroom exchange. |
| Module 6b project ticket | One paragraph covering the supervisor, production decision, first query, and proposed seeded synthetic source. Published as `2d88189`. [Ticket](Module06b/project-ticket.md). | The final-project implementation remains separate future work. |
| Module 6b reflection and audit | [Reflection](Reflections/ref06b.md), clear experiment limits, and [final evidence audit](Module06b/verification.json). | All local technical/written deliverables complete; actual pod defence and resulting peer feedback remain. |
| Final project | Story, data design, requirement map, backlog, team draft, and team pitch. Initial planning commit `5f4e7b6`. | Team agreements, instructor clarification on generated inputs, and all implementation/testing work. See [project progress](FinalProject/docs/progress.md). |

## Recent milestones

- **2 December:** completed Module 6a Tasks 5–7 and reflection, then Module 6b's permitted local fallback, JSON experiment, key-value homework, decision record, project ticket, and reflection. Each task was committed and pushed separately under the user's authorization. Live pod feedback remains a classroom step; optional Module 6a intense-track work was not selected.

- **2 December:** published Module 6a Task 3 after approval, then completed and reviewed Task 4. Query results still match; publication of the plans and operator timings was approved before Task 5.

- **11 November:** completed and published Modules 3–5 after review; wrote separate reports from their recorded results.
- **26 November:** completed and published Module 6a Tasks 1–2, then paused module work to focus on the Final Project Studio.
- **26 November:** selected the internship-inspired bottleneck idea, documented the synthetic-data scope, mapped the course requirements, and refined the story around a new product contract.
- **26 November:** prepared the expanded data design and a two-page team pitch, then collected the current documents and progress records for publication.

The final project has no generated dataset or implemented application yet. Its targets and numerical examples are assumptions, not AKL observations or measured improvement claims. Database files, CSV practice data, and Parquet outputs are not part of this progress publication.
