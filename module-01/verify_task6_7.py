"""Reproduce Module 1 Tasks 6-7 technical evidence without changing the database.

Run from the portfolio root: uv run python module-01/verify_task6_7.py
First generate/load telemetry using the existing scripts if the database is missing.
Writes task6-queries.sql, task6-evidence.md, task7-queries.sql, and task7-verification.md
beside this script (or in --output-dir). These evidence files are replaced on rerun.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import math
from pathlib import Path
import sqlite3
import time

TASK6 = [
    ('Readings per machine', 'SELECT machine, COUNT(*) AS n FROM readings GROUP BY machine;'),
    ('Peak vibration per machine', 'SELECT machine, MAX(vib_rms) AS peak_vib FROM readings GROUP BY machine;'),
    ('Readings above the 2.0 mm/s alarm threshold', 'SELECT COUNT(*) AS alarm_readings FROM readings WHERE vib_rms > 2.0;'),
]
PROMPT = ('Here is my SQLite table: readings(ts TEXT, machine TEXT, temp_c REAL, '
          'vib_rms REAL, spindle_load REAL). Write a query that returns, for each machine, '
          'the average spindle load for readings taken overnight (after 18:00), '
          'ordered by average load descending.')
INITIAL = '''SELECT machine, AVG(spindle_load) AS avg_load -- Show the machine and its average spindle load; AS names the calculated column avg_load.
FROM readings -- Read the stored machine measurements from the readings table.
WHERE time(ts) >= '18:00:00' -- Extract the clock time from ts and keep readings at 18:00 or later, including 18:00.
GROUP BY machine -- Group readings by machine so AVG is calculated separately for each machine.
ORDER BY avg_load DESC; -- Sort the averages from highest to lowest; the semicolon ends this SQL statement.'''
REVISED = '''SELECT machine, AVG(spindle_load) AS avg_load -- Show the machine and its average spindle load; AS names the calculated column avg_load.
FROM readings -- Read the stored machine measurements from the readings table.
WHERE time(ts) >= '18:00:00' -- Extract the clock time from ts and keep readings at 18:00 or later, including 18:00.
   OR time(ts) < '06:00:00' -- Also keep readings before 06:00; OR accepts either period, and 06:00 itself is excluded.
GROUP BY machine -- Group readings by machine so AVG is calculated separately for each machine.
ORDER BY avg_load DESC; -- Sort the averages from highest to lowest; the semicolon ends this SQL statement.'''


def explain_query(sql):
    """Keep the plan command on its own line so its comment cannot hide SELECT."""
    return "EXPLAIN QUERY PLAN -- Show how SQLite plans to execute the following query, rather than returning its data results.\n" + sql


def md_table(columns, rows):
    def cell(value):
        return ('NULL' if value is None else str(value)).replace('|', '\\|')
    return '\n'.join(['| ' + ' | '.join(columns) + ' |',
                      '| ' + ' | '.join('---' for _ in columns) + ' |'] +
                     ['| ' + ' | '.join(cell(v) for v in row) + ' |' for row in rows])


def run(connection, sql):
    start = time.perf_counter()
    cursor = connection.execute(sql)
    rows = cursor.fetchall()
    seconds = time.perf_counter() - start
    return [column[0] for column in cursor.description], rows, seconds


def execute(repo, output):
    output.mkdir(parents=True, exist_ok=True)
    db = repo / 'module-01/generate_telemetry.py/telemetry.db'
    source_csv = db.with_suffix('.csv')
    if not db.is_file() or not source_csv.is_file():
        raise SystemExit('Generate/load telemetry with the existing nested scripts first; see task6-evidence.md.')
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in (db, source_csv)}
    stamp = datetime.now(timezone.utc).isoformat(timespec='seconds')
    connection = sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)
    try:
        connection.execute('PRAGMA query_only=ON')
        assert connection.execute('PRAGMA integrity_check').fetchall() == [('ok',)]
        assert [r[1] for r in connection.execute('PRAGMA table_info(readings)')] == ['ts','machine','temp_c','vib_rms','spindle_load']
        count = connection.execute('SELECT COUNT(*) FROM readings').fetchone()[0]
        assert count == 172800, f'Unexpected source row count: {count}'
        task6_results = [run(connection, sql) for _, sql in TASK6]
        initial_result = run(connection, INITIAL)
        revised_result = run(connection, REVISED)
        plans = {label: run(connection, explain_query(sql))
                 for label, sql in [('Initial query', INITIAL), ('Revised query', REVISED)]}
        memberships = run(connection, '''SELECT machine, -- Show the machine name alongside the two reading counts.
            SUM(time(ts) >= '18:00:00') AS evening_rows, -- Count evening rows: SQLite gives 1 for a true condition and 0 for a false condition.
            SUM(time(ts) >= '18:00:00' OR time(ts) < '06:00:00') AS overnight_rows -- Count rows in either overnight period using the same 1-or-0 condition flags.
            FROM readings GROUP BY machine; -- Read the measurements and calculate these counts separately for each machine.''')
    finally:
        connection.close()

    # Independent verification from source CSV, not another SQL aggregation.
    counts, peaks, alarm = {}, {}, 0
    evening, overnight = {}, {}
    with source_csv.open(newline='', encoding='utf-8-sig') as handle:
        for row in csv.DictReader(handle):
            machine = row['machine']
            vib, load = float(row['vib_rms']), float(row['spindle_load'])
            timestamp = datetime.fromisoformat(row['ts'])
            counts[machine] = counts.get(machine, 0) + 1
            peaks[machine] = max(peaks.get(machine, -math.inf), vib)
            alarm += vib > 2.0
            if timestamp.hour >= 18:
                total, n = evening.get(machine, (0.0, 0))
                evening[machine] = total + load, n + 1
            if timestamp.hour >= 18 or timestamp.hour < 6:
                total, n = overnight.get(machine, (0.0, 0))
                overnight[machine] = total + load, n + 1
    assert dict(task6_results[0][1]) == counts == {'cnc-01':57600,'cnc-02':57600,'cnc-03':57600}
    assert dict(task6_results[1][1]) == peaks
    assert task6_results[2][1] == [(alarm,)]
    for result, reference in [(initial_result, evening), (revised_result, overnight)]:
        for machine, average in result[1]:
            assert math.isclose(average, reference[machine][0] / reference[machine][1], rel_tol=1e-10)
        assert set(dict(result[1])) == set(reference)
        assert [r[1] for r in result[1]] == sorted([r[1] for r in result[1]], reverse=True)
    assert all(n == 14400 for _, n in evening.values())
    assert all(n == 28800 for _, n in overnight.values())

    # Isolated boundary proof; the user's telemetry database is never altered.
    times = ['17:59:59','18:00:00','23:59:59','00:00:00','05:59:59','06:00:00']
    fixture = sqlite3.connect(':memory:')
    try:
        fixture.execute('CREATE TABLE boundary(ts TEXT)')
        fixture.executemany('INSERT INTO boundary VALUES (?)', [('2026-01-05 '+t,) for t in times])
        boundary_sql = '''SELECT time(ts) AS time_of_day, -- Extract the test timestamp clock time and name this result column time_of_day.
            time(ts) >= '18:00:00' AS initial_includes, -- Return 1 for an evening time and 0 otherwise; name the flag initial_includes.
            (time(ts) >= '18:00:00' OR time(ts) < '06:00:00') AS revised_includes -- Return 1 inside the defined overnight window and 0 outside it; name the flag revised_includes.
            FROM boundary ORDER BY rowid; -- Read the test rows in insertion order; the semicolon ends the statement.'''
        boundary = run(fixture, boundary_sql)
        assert [r[2] for r in boundary[1]] == [0,1,1,1,1,0]
    finally:
        fixture.close()
    for path, digest in before.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest

    provenance = [f'Executed at (UTC): `{stamp}`.', f'SQLite: `{sqlite3.sqlite_version}`.',
                  'Source: `module-01/generate_telemetry.py/telemetry.db`, opened read-only.',
                  f'Database SHA-256: `{before[db]}`.',
                  'Timings are one local wall-clock measurement of execution plus fetching, not SQLite shell timer output or a benchmark.',
                  'The rows are synthetic course data. Their timestamps have no declared timezone.']
    task6 = ['# Module 1 — Task 6: Telemetry evidence', '',
             'Technical evidence generated by the assistant from the existing local database; original scripts and data were not changed.', '',
             '## Rebuild the data', '',
             'The existing generator and loader are inside a folder named `generate_telemetry.py`; it is a folder, not the executable script itself.', '',
             '```bash', 'uv run python module-01/generate_telemetry.py/generator.py',
             'uv run python module-01/generate_telemetry.py/load_telemetry.py', '```', '',
             'The first command generates a CSV. The second rebuilds the readings table from that CSV, replacing its previous contents. Both files are saved beside those scripts.', '',
             '- [Generator](generate_telemetry.py/generator.py)', '- [Loader](generate_telemetry.py/load_telemetry.py)',
             '- [Queries](task6-queries.sql)', '', '## Database size and row count', '',
             f'- File size: **{db.stat().st_size:,} bytes** ({db.stat().st_size / 1_000_000:.3f} MB).',
             f'- Total readings: **{count:,}**.',
             '- The database is local and runs without a separate database-server service.',
             '- This exercise uses the existing laptop; a cloud deployment would add provider-dependent hosting charges paid by the project owner or organisation.',
             '- Local execution and size demonstrate this example; they do not prove that every future workload can avoid a server.', '']
    for (title, sql), (columns, rows, elapsed) in zip(TASK6, task6_results):
        task6 += ['## '+title, '', '```sql', sql, '```', '', md_table(columns, rows), '', f'Measured execution + fetch: `{elapsed:.9f}` seconds.', '']
    task6 += ['## Verification', '', 'All three results matched an independent calculation over the source CSV. The database and CSV hashes were unchanged after verification.', '',
              'Only the first of the existing Task 6 screenshots shows a matching result. Screenshots with peak/alarm SQL but old count results are retained as historical screenshots and are not used as proof of those two answers.', '',
              '## Source and timing notes', '', *provenance, '']
    (output/'task6-evidence.md').write_text('\n'.join(task6), encoding='utf-8')
    (output/'task6-queries.sql').write_text('\n\n'.join('-- '+title+'\n'+sql for title, sql in TASK6)+'\n', encoding='utf-8')

    task7 = ['# Module 1 — Task 7: AI-query verification', '',
             'New technical verification prepared with assistant help. This records actual executions; it does not claim the student independently performed them.', '',
             '## Exact prompt used for this exercise', '', '> '+PROMPT, '',
             '## Initial AI-generated query', '', '```sql', INITIAL, '```', '', md_table(initial_result[0], initial_result[1]), '',
             f'Measured execution + fetch: `{initial_result[2]:.9f}` seconds.', '',
             '## Break it: clarify the time window', '',
             'The prompt is ambiguous: "after 18:00" can mean evening-only, while "overnight" can include the hours after midnight. The initial query answers the evening-only interpretation. It excludes early-morning readings.', '',
             'For the revised query, overnight is explicitly defined as **18:00 inclusive to 06:00 exclusive**. This is an interpretation chosen for the verification exercise, not an additional rule stated by the lecturer.', '',
             '```sql', REVISED, '```', '', md_table(revised_result[0], revised_result[1]), '',
             f'Measured execution + fetch: `{revised_result[2]:.9f}` seconds.', '',
             '## Membership counts', '', md_table(memberships[0], memberships[1]), '',
             '## Boundary test', '',
             'A separate in-memory table was populated with the six boundary times below. 1 means included; 0 means excluded. No fixture rows were inserted into telemetry.db.', '',
             '```sql', boundary_sql, '```', '', md_table(boundary[0], boundary[1]), '',
             '## EXPLAIN QUERY PLAN', '']
    for label, sql in [('Initial query', INITIAL), ('Revised query', REVISED)]:
        columns, rows, _ = plans[label]
        task7 += ['### '+label, '', '```sql', explain_query(sql), '```', '', md_table(columns, rows), '']
    task7 += ['The plans show `SCAN readings`: SQLite reads the table for this aggregation. Temporary structures may be used for grouping and sorting. A full scan is an execution strategy, not itself proof that the result is wrong.', '',
              '## Verification findings', '',
              'Both queries execute and return one average per machine in descending order. The initial query considers only evening rows; the revised query also includes the early-morning period under the explicitly defined overnight window. Independent CSV calculations matched both sets of averages. Boundary tests confirmed that 18:00 is included and 06:00 is excluded by the revised query.', '',
              '## Personal verification paragraph — still to write', '',
              'After reviewing or repeating the checks, write a short paragraph in your own words explaining what the AI query got right, how you interpreted overnight, and how you checked its results. The technical record above is not a substitute for that personal explanation.', '',
              '## Reproduce the technical checks', '', '```bash', 'uv run python module-01/verify_task6_7.py', '```', '',
              'This replaces these generated evidence files and leaves the source database unchanged.', '',
              '## Source and timing notes', '', *provenance, '']
    (output/'task7-verification.md').write_text('\n'.join(task7), encoding='utf-8')
    (output/'task7-queries.sql').write_text('-- Initial interpretation: evening-only\n'+INITIAL+'\n\n-- Revised: overnight 18:00 inclusive to 06:00 exclusive\n'+REVISED+'\n\n-- Profile initial\n'+explain_query(INITIAL)+'\n\n-- Profile revised\n'+explain_query(REVISED)+'\n', encoding='utf-8')
    print('Task 6:',count,'rows;',db.stat().st_size,'bytes; counts',counts,'peaks',peaks,'alarm readings',alarm)
    print('Task 7: initial and revised averages matched independent CSV calculations; six boundary cases passed.')
    print('Database and CSV unchanged. Technical evidence saved in',output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo-root', type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument('--output-dir', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    execute(args.repo_root.resolve(), args.output_dir.resolve())
