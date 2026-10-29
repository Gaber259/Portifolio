-- Initial interpretation: evening-only
SELECT machine, AVG(spindle_load) AS avg_load
FROM readings
WHERE time(ts) >= '18:00:00'
GROUP BY machine
ORDER BY avg_load DESC;

-- Revised: overnight 18:00 inclusive to 06:00 exclusive
SELECT machine, AVG(spindle_load) AS avg_load
FROM readings
WHERE time(ts) >= '18:00:00'
   OR time(ts) < '06:00:00'
GROUP BY machine
ORDER BY avg_load DESC;

-- Profile initial
EXPLAIN QUERY PLAN SELECT machine, AVG(spindle_load) AS avg_load
FROM readings
WHERE time(ts) >= '18:00:00'
GROUP BY machine
ORDER BY avg_load DESC;

-- Profile revised
EXPLAIN QUERY PLAN SELECT machine, AVG(spindle_load) AS avg_load
FROM readings
WHERE time(ts) >= '18:00:00'
   OR time(ts) < '06:00:00'
GROUP BY machine
ORDER BY avg_load DESC;
