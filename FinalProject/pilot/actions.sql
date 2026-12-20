CREATE TABLE IF NOT EXISTS improvement_action (
    action_id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(action_id)) > 0),
    shift_id TEXT NOT NULL REFERENCES shift(shift_id),
    station TEXT NOT NULL CHECK (station IN
        ('preparation', 'machining', 'assembly', 'inspection', 'packing')),
    description TEXT NOT NULL CHECK (length(trim(description)) > 0),
    owner TEXT NOT NULL CHECK (length(trim(owner)) > 0),
    status TEXT NOT NULL DEFAULT 'reported' CHECK (status IN
        ('reported', 'assigned', 'in_progress', 'completed', 'reviewed'))
) STRICT;

CREATE TABLE IF NOT EXISTS action_history (
    history_id INTEGER PRIMARY KEY,
    action_id TEXT NOT NULL REFERENCES improvement_action(action_id),
    old_status TEXT NOT NULL,
    new_status TEXT NOT NULL,
    changed_at TEXT NOT NULL
) STRICT;

CREATE TRIGGER IF NOT EXISTS action_starts_reported
BEFORE INSERT ON improvement_action
WHEN NEW.status <> 'reported'
BEGIN
    SELECT RAISE(ABORT, 'New actions must start as reported');
END;

CREATE TRIGGER IF NOT EXISTS action_status_in_order
BEFORE UPDATE OF status ON improvement_action
WHEN OLD.status <> NEW.status AND NEW.status IS NOT CASE OLD.status
    WHEN 'reported' THEN 'assigned'
    WHEN 'assigned' THEN 'in_progress'
    WHEN 'in_progress' THEN 'completed'
    WHEN 'completed' THEN 'reviewed'
END
BEGIN
    SELECT RAISE(ABORT, 'Follow reported, assigned, in_progress, completed, reviewed');
END;

CREATE TRIGGER IF NOT EXISTS log_action_status
AFTER UPDATE OF status ON improvement_action
WHEN OLD.status <> NEW.status
BEGIN
    INSERT INTO action_history (action_id, old_status, new_status, changed_at)
    VALUES (NEW.action_id, OLD.status, NEW.status, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
END;
