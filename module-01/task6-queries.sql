-- Readings per machine
SELECT machine, COUNT(*) AS n FROM readings GROUP BY machine;

-- Peak vibration per machine
SELECT machine, MAX(vib_rms) AS peak_vib FROM readings GROUP BY machine;

-- Readings above the 2.0 mm/s alarm threshold
SELECT COUNT(*) AS alarm_readings FROM readings WHERE vib_rms > 2.0;
