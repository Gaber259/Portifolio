-- Module 4 course schema. Run in a NEW practice database.
-- CREATE statements deliberately fail rather than erase existing tables.
PRAGMA foreign_keys = ON;

CREATE TABLE sensor (
    sensor_id INTEGER PRIMARY KEY,
    machine_id TEXT NOT NULL,
    metric TEXT NOT NULL CHECK (metric IN ('temp_c', 'vib_rms', 'spindle_load')),
    unit TEXT NOT NULL,
    UNIQUE (machine_id, metric)
) STRICT;

CREATE TABLE reading (
    reading_id INTEGER PRIMARY KEY,
    sensor_id INTEGER NOT NULL REFERENCES sensor(sensor_id),
    ts TEXT NOT NULL,
    value REAL NOT NULL,
    interval_s INTEGER NOT NULL CHECK (interval_s > 0),
    -- Course name retained: value * seconds is NOT joules for these metrics.
    energy_j REAL GENERATED ALWAYS AS (value * interval_s) VIRTUAL,
    CHECK (value >= -273.15 AND value <= 5000)
) STRICT;
