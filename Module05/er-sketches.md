# Round 1 — the two ER sketches

The left side stores machine, job, and catalog facts together. The right side separates them and keeps the job-part association as a junction table. PK means primary key; FK means foreign key.

```mermaid
flowchart LR
    subgraph BEFORE[Before: one flat relation]
        F["FLAT_JOBPART<br/>Candidate key: job_id + part_no<br/>job_id<br/>machine_id<br/>site<br/>technician<br/>part_no<br/>part_price TEXT<br/>done_on"]
    end
    subgraph AFTER[After: third normal form]
        direction TB
        M["MACHINE<br/>PK machine_id<br/>site"]
        J["JOB<br/>PK job_id<br/>FK machine_id<br/>technician<br/>done_on"]
        P["PART<br/>PK part_no<br/>part_price REAL"]
        JP["JOB_PART<br/>PK + FK job_id<br/>PK + FK part_no"]
        M -->|one to many| J
        J -->|one to many| JP
        P -->|one to many| JP
    end
    F ~~~ M
```

Each job belongs to one machine; a machine can have many jobs. Each job-part row belongs to one job and one catalog part, allowing many jobs to use many parts. The composite key allows at most one occurrence of a part per job; the fixture has no quantity field.

**Gate answer:** the duplicated site attribute disappears from job/job-part storage, and the catalog price disappears from the job-part row. The domain dependency `machine_id → site` still holds; normalization moves the fact into the machine relation rather than making that dependency disappear.
