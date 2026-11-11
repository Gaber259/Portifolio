-- Enable before the transaction; every application connection must do this too.
PRAGMA foreign_keys = ON;
BEGIN;
CREATE TABLE machine (
    machine_id TEXT PRIMARY KEY NOT NULL,
    site TEXT NOT NULL
);
CREATE TABLE part (
    part_no TEXT PRIMARY KEY NOT NULL,
    part_price REAL NOT NULL CHECK (part_price >= 0)
);
CREATE TABLE job (
    job_id INTEGER PRIMARY KEY,
    machine_id TEXT NOT NULL REFERENCES machine(machine_id),
    technician TEXT NOT NULL,
    done_on TEXT NOT NULL
);
CREATE TABLE job_part (
    job_id INTEGER NOT NULL REFERENCES job(job_id),
    part_no TEXT NOT NULL REFERENCES part(part_no),
    PRIMARY KEY (job_id, part_no)
);
INSERT INTO machine SELECT DISTINCT machine_id, site FROM flat_jobpart;
INSERT INTO part SELECT DISTINCT part_no, CAST(part_price AS REAL) FROM flat_jobpart;
INSERT INTO job SELECT DISTINCT job_id, machine_id, technician, done_on FROM flat_jobpart;
INSERT INTO job_part SELECT DISTINCT job_id, part_no FROM flat_jobpart;
COMMIT;
