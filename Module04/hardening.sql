-- Optional improvements, applied AFTER the course baseline has been tested.
-- Not a security boundary against a writer who can change the schema.
DROP TRIGGER trg_reading_audit;
CREATE TRIGGER trg_reading_audit
AFTER UPDATE OF value ON reading
FOR EACH ROW
WHEN NEW.value IS NOT OLD.value
BEGIN
    INSERT INTO audit(reading_id, old_value, new_value)
    VALUES (NEW.reading_id, OLD.value, NEW.value);
END;

-- UPSERT can UPDATE a reading from below to above the vibration threshold.
-- This records an event; lowering a value does not erase previous alarms.
CREATE TRIGGER trg_vib_alarm_update
AFTER UPDATE OF value, sensor_id ON reading
FOR EACH ROW
WHEN NEW.value > 2.0
 AND (SELECT metric FROM sensor WHERE sensor_id = NEW.sensor_id) = 'vib_rms'
 AND (OLD.value <= 2.0 OR NEW.sensor_id <> OLD.sensor_id)
BEGIN
    INSERT INTO alarm(sensor_id, ts, value, reason)
    VALUES (NEW.sensor_id, NEW.ts, NEW.value, 'vibration crossed 2.0 mm/s on update');
END;

CREATE TRIGGER trg_audit_no_update
BEFORE UPDATE ON audit
BEGIN
    SELECT RAISE(ABORT, 'audit rows cannot be updated');
END;

CREATE TRIGGER trg_audit_no_delete
BEFORE DELETE ON audit
BEGIN
    SELECT RAISE(ABORT, 'audit rows cannot be deleted');
END;
