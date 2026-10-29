-- Initial interpretation: evening-only
SELECT machine, AVG(spindle_load) AS avg_load -- Show the machine and its average spindle load; AS names the calculated column avg_load.
FROM readings -- Read the stored machine measurements from the readings table.
WHERE time(ts) >= '18:00:00' -- Extract the clock time from ts and keep readings at 18:00 or later, including 18:00.
GROUP BY machine -- Group readings by machine so AVG is calculated separately for each machine.
ORDER BY avg_load DESC; -- Sort the averages from highest to lowest; the semicolon ends this SQL statement.

-- Revised: overnight 18:00 inclusive to 06:00 exclusive
SELECT machine, AVG(spindle_load) AS avg_load -- Show the machine and its average spindle load; AS names the calculated column avg_load.
FROM readings -- Read the stored machine measurements from the readings table.
WHERE time(ts) >= '18:00:00' -- Extract the clock time from ts and keep readings at 18:00 or later, including 18:00.
   OR time(ts) < '06:00:00' -- Also keep readings before 06:00; OR accepts either period, and 06:00 itself is excluded.
GROUP BY machine -- Group readings by machine so AVG is calculated separately for each machine.
ORDER BY avg_load DESC; -- Sort the averages from highest to lowest; the semicolon ends this SQL statement.

-- Profile initial
EXPLAIN QUERY PLAN -- Show how SQLite plans to execute the following query, rather than returning its data results.
SELECT machine, AVG(spindle_load) AS avg_load -- Show the machine and its average spindle load; AS names the calculated column avg_load.
FROM readings -- Read the stored machine measurements from the readings table.
WHERE time(ts) >= '18:00:00' -- Extract the clock time from ts and keep readings at 18:00 or later, including 18:00.
GROUP BY machine -- Group readings by machine so AVG is calculated separately for each machine.
ORDER BY avg_load DESC; -- Sort the averages from highest to lowest; the semicolon ends this SQL statement.

-- Profile revised
EXPLAIN QUERY PLAN -- Show how SQLite plans to execute the following query, rather than returning its data results.
SELECT machine, AVG(spindle_load) AS avg_load -- Show the machine and its average spindle load; AS names the calculated column avg_load.
FROM readings -- Read the stored machine measurements from the readings table.
WHERE time(ts) >= '18:00:00' -- Extract the clock time from ts and keep readings at 18:00 or later, including 18:00.
   OR time(ts) < '06:00:00' -- Also keep readings before 06:00; OR accepts either period, and 06:00 itself is excluded.
GROUP BY machine -- Group readings by machine so AVG is calculated separately for each machine.
ORDER BY avg_load DESC; -- Sort the averages from highest to lowest; the semicolon ends this SQL statement.
