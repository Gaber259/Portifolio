-- Task 4 alternative A: single-table inheritance.
-- Run in a NEW, EMPTY database, not legacy.db or the alternative-B database.
-- Partial/disjoint specialization: generic machines are allowed; both subtypes at once are not.
PRAGMA foreign_keys = ON;

CREATE TABLE machine (
    machine_id INTEGER PRIMARY KEY CHECK (machine_id >= 1),
    serial_no TEXT NOT NULL UNIQUE,
    site TEXT NOT NULL,
    installed DATE NOT NULL,
    machine_type TEXT NOT NULL
        CHECK (machine_type IN ('generic', 'cnc_mill', 'injection_molder')),
    axis_count INTEGER,
    spindle_rpm INTEGER,
    clamp_force_kn REAL,
    screw_diameter_mm REAL,

    CONSTRAINT ck_machine_subtype_attributes CHECK (
        (machine_type = 'generic'
            AND axis_count IS NULL AND spindle_rpm IS NULL
            AND clamp_force_kn IS NULL AND screw_diameter_mm IS NULL)
        OR
        (machine_type = 'cnc_mill'
            AND axis_count IS NOT NULL
            AND typeof(axis_count) = 'integer' AND axis_count >= 1
            AND spindle_rpm IS NOT NULL
            AND typeof(spindle_rpm) = 'integer' AND spindle_rpm > 0
            AND clamp_force_kn IS NULL AND screw_diameter_mm IS NULL)
        OR
        (machine_type = 'injection_molder'
            AND axis_count IS NULL AND spindle_rpm IS NULL
            AND clamp_force_kn IS NOT NULL
            AND typeof(clamp_force_kn) IN ('integer', 'real') AND clamp_force_kn > 0
            AND screw_diameter_mm IS NOT NULL
            AND typeof(screw_diameter_mm) IN ('integer', 'real') AND screw_diameter_mm > 0)
    )
);
