-- A repeated sensor/timestamp pair must conflict before UPSERT can handle it.
CREATE UNIQUE INDEX ux_reading_sensor_ts ON reading(sensor_id, ts);
