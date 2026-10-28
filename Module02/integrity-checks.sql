-- Module 2, Task 2: read-only integrity checks.
-- Open Module02/legacy.db first. The first five statements are the supplied checks.
-- In DB Browser: run one complete statement at a time.
-- SQLite shell only: enter .timer on on a separate line, without an inline comment.
-- Dot-commands are not SQL and are therefore not executed by this script.

-- defect-1: Orphan maintenance jobs
SELECT m.job_id, m.machine_name
FROM maint_job m
LEFT JOIN machine x ON m.machine_name = x.machine_name
WHERE x.machine_name IS NULL;

-- defect-2: Duplicate natural part keys
SELECT part_no, COUNT(*) AS copies
FROM part
GROUP BY part_no
HAVING COUNT(*) > 1;

-- defect-3: Prices compared as text
SELECT part_no, unit_price
FROM part
WHERE unit_price < '15';

-- defect-4: Malformed installation dates
SELECT machine_name, installed
FROM machine
WHERE installed NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]';

-- defect-5: A join against a comma-separated parts list
SELECT j.job_id, p.description
FROM maint_job j
JOIN part p ON p.part_no = j.parts_used;

-- price-storage: Confirm the storage class
SELECT part_no, unit_price, typeof(unit_price) AS storage_class
FROM part;

-- price-numeric-control: Numeric comparison control
SELECT part_no, unit_price
FROM part
WHERE CAST(unit_price AS REAL) < 15;

-- join-missing-job: Prove that a populated multi-part job has no naive-join match
SELECT j.job_id, j.parts_used
FROM maint_job j
WHERE j.parts_used IS NOT NULL
  AND j.parts_used LIKE '%,%'
  AND NOT EXISTS (
      SELECT 1 FROM part p WHERE p.part_no = j.parts_used
  );
