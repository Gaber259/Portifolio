-- Task 4 alternative B: class-table inheritance.
-- Run in a NEW, EMPTY database, not legacy.db or the alternative-A database.
-- A child shares its parent's machine_id; common attributes live only in machine.
-- Partial/disjoint: a parent can have no child, but cannot belong to both subtypes.
-- Foreign keys must be enabled on EACH connection using these tables.
PRAGMA foreign_keys = ON;

CREATE TABLE machine (
    machine_id INTEGER PRIMARY KEY CHECK (machine_id >= 1),
    serial_no TEXT NOT NULL UNIQUE,
    site TEXT NOT NULL,
    installed DATE NOT NULL
);

CREATE TABLE cnc_mill (
    machine_id INTEGER PRIMARY KEY,
    axis_count INTEGER NOT NULL
        CHECK (typeof(axis_count) = 'integer' AND axis_count >= 1),
    spindle_rpm INTEGER NOT NULL
        CHECK (typeof(spindle_rpm) = 'integer' AND spindle_rpm > 0),
    FOREIGN KEY (machine_id) REFERENCES machine(machine_id) ON DELETE CASCADE
);

CREATE TABLE injection_molder (
    machine_id INTEGER PRIMARY KEY,
    clamp_force_kn REAL NOT NULL
        CHECK (typeof(clamp_force_kn) IN ('integer', 'real') AND clamp_force_kn > 0),
    screw_diameter_mm REAL NOT NULL
        CHECK (typeof(screw_diameter_mm) IN ('integer', 'real') AND screw_diameter_mm > 0),
    FOREIGN KEY (machine_id) REFERENCES machine(machine_id) ON DELETE CASCADE
);

-- Foreign keys alone do not prevent membership in both child tables.
-- Guard INSERT and machine_id UPDATE in BOTH directions.
CREATE TRIGGER cnc_mill_disjoint_insert
BEFORE INSERT ON cnc_mill
WHEN EXISTS (SELECT 1 FROM injection_molder WHERE machine_id = NEW.machine_id)
BEGIN
    SELECT RAISE(ABORT, 'machine already belongs to injection_molder');
END;

CREATE TRIGGER cnc_mill_disjoint_update
BEFORE UPDATE OF machine_id ON cnc_mill
WHEN EXISTS (SELECT 1 FROM injection_molder WHERE machine_id = NEW.machine_id)
BEGIN
    SELECT RAISE(ABORT, 'machine already belongs to injection_molder');
END;

CREATE TRIGGER injection_molder_disjoint_insert
BEFORE INSERT ON injection_molder
WHEN EXISTS (SELECT 1 FROM cnc_mill WHERE machine_id = NEW.machine_id)
BEGIN
    SELECT RAISE(ABORT, 'machine already belongs to cnc_mill');
END;

CREATE TRIGGER injection_molder_disjoint_update
BEFORE UPDATE OF machine_id ON injection_molder
WHEN EXISTS (SELECT 1 FROM cnc_mill WHERE machine_id = NEW.machine_id)
BEGIN
    SELECT RAISE(ABORT, 'machine already belongs to cnc_mill');
END;
