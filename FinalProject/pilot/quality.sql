CREATE TABLE IF NOT EXISTS product_revision (
    revision_id TEXT PRIMARY KEY NOT NULL,
    product_name TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS test_spec (
    revision_id TEXT NOT NULL REFERENCES product_revision(revision_id),
    test_code TEXT NOT NULL,
    unit TEXT NOT NULL,
    lower_limit INTEGER NOT NULL,
    upper_limit INTEGER NOT NULL CHECK (upper_limit >= lower_limit),
    PRIMARY KEY (revision_id, test_code)
) STRICT;

CREATE TABLE IF NOT EXISTS specimen (
    specimen_id TEXT PRIMARY KEY NOT NULL,
    revision_id TEXT NOT NULL REFERENCES product_revision(revision_id),
    phase TEXT NOT NULL CHECK (phase IN ('prototype', 'pilot')),
    part_id INTEGER UNIQUE REFERENCES part(part_id),
    CHECK ((phase = 'pilot') = (part_id IS NOT NULL)),
    UNIQUE (specimen_id, revision_id)
) STRICT;

CREATE TABLE IF NOT EXISTS test_measurement (
    specimen_id TEXT NOT NULL,
    revision_id TEXT NOT NULL,
    test_code TEXT NOT NULL,
    measured_s INTEGER NOT NULL CHECK (measured_s >= 0),
    value INTEGER NOT NULL,
    PRIMARY KEY (specimen_id, test_code),
    FOREIGN KEY (specimen_id, revision_id) REFERENCES specimen(specimen_id, revision_id),
    FOREIGN KEY (revision_id, test_code) REFERENCES test_spec(revision_id, test_code)
) STRICT;

CREATE VIEW IF NOT EXISTS test_outcome AS
SELECT s.specimen_id, s.revision_id, s.phase, s.part_id, req.test_code, req.unit,
       req.lower_limit, req.upper_limit, m.value, m.measured_s,
       CASE
           WHEN m.value IS NULL THEN 'pending'
           WHEN m.value BETWEEN req.lower_limit AND req.upper_limit THEN 'pass'
           ELSE 'fail'
       END AS outcome
FROM specimen AS s
JOIN test_spec AS req USING (revision_id)
LEFT JOIN test_measurement AS m
  ON m.specimen_id = s.specimen_id AND m.revision_id = req.revision_id AND m.test_code = req.test_code;

CREATE VIEW IF NOT EXISTS specimen_outcome AS
SELECT specimen_id, revision_id, phase, part_id,
       CASE
           WHEN SUM(outcome = 'fail') > 0 THEN 'fail'
           WHEN SUM(outcome = 'pending') > 0 THEN 'pending'
           ELSE 'pass'
       END AS outcome
FROM test_outcome
GROUP BY specimen_id, revision_id, phase, part_id;
