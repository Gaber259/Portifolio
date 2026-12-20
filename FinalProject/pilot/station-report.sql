-- Read one shift. Aggregate operations and stops separately before joining them.
WITH selected AS (
    SELECT shift_id, duration_s
    FROM shift
    WHERE shift_id = :shift_id
),
operations_by_station AS (
    SELECT o.station,
           COUNT(CASE WHEN o.finished_s <= s.duration_s THEN 1 END) AS finished,
           SUM(o.started_s IS NULL OR o.started_s >= s.duration_s) AS waiting,
           SUM(o.started_s IS NOT NULL AND o.started_s < s.duration_s
               AND (o.finished_s IS NULL OR o.finished_s > s.duration_s)) AS in_process,
           AVG(MIN(COALESCE(o.started_s, s.duration_s), s.duration_s) - o.arrived_s) AS average_wait_s
    FROM selected AS s
    JOIN part AS p USING (shift_id)
    JOIN operation AS o USING (part_id)
    WHERE o.arrived_s < s.duration_s
    GROUP BY o.station
),
clipped_stops AS (
    SELECT d.station, d.starts_s, MIN(d.ends_s, s.duration_s) AS ends_s, d.stop_id
    FROM selected AS s
    JOIN downtime AS d USING (shift_id)
    WHERE d.starts_s < s.duration_s
),
ordered_stops AS (
    SELECT *,
           MAX(ends_s) OVER (
               PARTITION BY station ORDER BY starts_s, ends_s, stop_id
               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
           ) AS previous_end
    FROM clipped_stops
),
downtime_by_station AS (
    SELECT station,
           SUM(MAX(0, ends_s - MAX(starts_s, COALESCE(previous_end, starts_s)))) AS downtime_s
    FROM ordered_stops
    GROUP BY station
),
stations AS (
    SELECT station FROM operations_by_station
    UNION
    SELECT station FROM downtime_by_station
)
SELECT stations.station, COALESCE(o.finished, 0), COALESCE(o.waiting, 0),
       COALESCE(o.in_process, 0), COALESCE(o.average_wait_s, 0),
       COALESCE(d.downtime_s, 0)
FROM stations
LEFT JOIN operations_by_station AS o USING (station)
LEFT JOIN downtime_by_station AS d USING (station)
ORDER BY stations.station;
