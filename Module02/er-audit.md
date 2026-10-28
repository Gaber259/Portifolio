# Module 2 — ER audit

## Reconstructed ER diagram

This diagram sketches the intended model behind the supplied legacy schema. It was drafted with AI assistance; cardinality queries and their measured findings are still to be added.

```mermaid
erDiagram
    MACHINE ||--o{ MAINTENANCE_JOB : "has"
    TECHNICIAN ||--o{ MAINTENANCE_JOB : "performs"
    MAINTENANCE_JOB }o--o{ PART : "uses"

    MACHINE {
        int machine_id PK
        string machine_name
        string serial_no
        string site
        date installed
    }

    TECHNICIAN {
        int technician_id PK
        string name
    }

    MAINTENANCE_JOB {
        int job_id PK
        int machine_id FK
        int technician_id FK
        date done_on
    }

    PART {
        string part_no PK
        string description
        decimal unit_price
    }
```

## Entities and proposed keys

| Entity | Attributes | Intended/proposed primary key |
| --- | --- | --- |
| Machine | machine_id, machine_name, serial_no, site, installed | machine_id (proposed new identifier) |
| Part | part_no, description, unit_price | part_no (intended natural key; currently duplicated) |
| MaintenanceJob | job_id, machine_id, technician_id, done_on | job_id (existing attribute, currently unconstrained) |
| Technician | technician_id, name | technician_id (proposed new identifier) |

PK means primary key; FK means foreign key.

## How to read the relationships

- **Machine to MaintenanceJob — intended 1:n:** a machine can have zero or many maintenance jobs; each job should reference one machine.
- **Technician to MaintenanceJob — intended 1:n:** a technician can perform zero or many jobs; each job is assumed to record one technician.
- **MaintenanceJob to Part — intended m:n:** a job can use zero or many part types, and a part type can appear in zero or many jobs.
- **1:1:** no separate one-to-one relationship is identified in this reconstruction.

## Reconstruction assumptions

- The legacy tables currently declare no primary keys, foreign keys, or NOT NULL constraints. The identifiers and FK attributes drawn above describe a proposed design.
- Technician is currently hidden in the maint_job.technician text column; a separate Technician entity is proposed.
- The legacy unit_price, installed, and done_on columns are TEXT. The diagram's decimal and date types describe their intended meanings.
- The legacy parts_used list hides the job-to-part relationship. A junction table would implement that m:n relationship in a normalized schema; it is omitted from this conceptual diagram.
- The job referring to cnc-05 has no matching machine, so the legacy data violates the intended machine relationship.
- Sample counts can show observed relationships, but the universal cardinalities and optionality also depend on business rules.

## Cardinality evidence

Pending: run the counting queries against Module02/legacy.db and record their actual outputs. This diagram alone does not complete Task 1.
