-- Same correction policy as the assignment: replay updates value only.
-- interval_s and the existing reading_id are retained on conflict.
INSERT INTO reading(sensor_id, ts, value, interval_s)
VALUES (?, ?, ?, ?)
ON CONFLICT(sensor_id, ts) DO UPDATE SET value = excluded.value;
