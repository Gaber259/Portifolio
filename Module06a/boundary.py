"""Task 5: 1,000 point writes/lookups, with explicit transaction controls."""
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import sqlite3
from statistics import median
from time import perf_counter
import duckdb

HERE = Path(__file__).resolve().parent
N, RUNS = 1000, 5
ROWS = [(i, f'k{i}', i * 1.5) for i in range(N)]


def run(engine, mode):
    con = (sqlite3.connect(':memory:') if engine == 'sqlite'
           else duckdb.connect(config={'threads': 1}))
    try:
        con.execute('CREATE TABLE s(id INTEGER PRIMARY KEY, k TEXT, v DOUBLE)')
        start = perf_counter()
        if mode != 'course_loop':
            con.execute('BEGIN TRANSACTION')
        if mode == 'transaction_executemany':
            con.executemany('INSERT INTO s VALUES (?,?,?)', ROWS)
        else:
            for row in ROWS:
                con.execute('INSERT INTO s VALUES (?,?,?)', row)
        # Course loop: SQLite implicitly batches; DuckDB commits each statement.
        if engine == 'sqlite' or mode != 'course_loop':
            con.commit()
        insert_ms = (perf_counter() - start) * 1000
        start = perf_counter()
        found = [con.execute('SELECT v FROM s WHERE id=?', [i]).fetchone() for i in range(N)]
        lookup_ms = (perf_counter() - start) * 1000
        if found != [(row[2],) for row in ROWS]:
            raise ValueError('Point lookup mismatch')
        if con.execute('SELECT * FROM s ORDER BY id').fetchall() != ROWS:
            raise ValueError('Inserted content mismatch')
        if con.execute('SELECT v FROM s WHERE id=?', [N]).fetchone() is not None:
            raise ValueError('Missing-key check failed')
        prefix = 'EXPLAIN QUERY PLAN ' if engine == 'sqlite' else 'EXPLAIN '
        plan = con.execute(prefix + 'SELECT v FROM s WHERE id=?', [N//2]).fetchall()
        return {'insert_ms': insert_ms, 'lookup_ms': lookup_ms, 'lookup_plan': plan}
    finally:
        con.close()


def main():
    result = {'run_utc': datetime.now(timezone.utc).isoformat(),
              'python': platform.python_version(), 'sqlite': sqlite3.sqlite_version,
              'duckdb': duckdb.__version__, 'duckdb_threads': 1, 'rows': N, 'runs': RUNS,
              'method': 'Fresh in-memory tables; prebuilt identical rows. One discarded warm-up per condition, '
                        'five runs alternating engine order. Insert timing includes BEGIN/commit where used; '
                        'lookup timing includes execute/fetchone and building the result list. '
                        'Content and missing-key checks are outside timings. No disk durability measured.',
              'cases': {}}
    lines = ['# Task 5 — point writes and lookups', '', result['method'], '',
             '| Mode | Engine | Insert median ms | Lookup median ms | Insert range ms | Lookup range ms |',
             '| --- | --- | ---: | ---: | --- | --- |']
    for mode in ('course_loop', 'transaction_loop', 'transaction_executemany'):
        for engine in ('sqlite', 'duckdb'):
            run(engine, mode)
        samples = {'sqlite': [], 'duckdb': []}
        for i in range(RUNS):
            for engine in (('sqlite', 'duckdb') if i % 2 == 0 else ('duckdb', 'sqlite')):
                samples[engine].append(run(engine, mode))
        result['cases'][mode] = {}
        for engine, values in samples.items():
            stats = {key: {'median': median(v[key] for v in values),
                           'min': min(v[key] for v in values), 'max': max(v[key] for v in values)}
                     for key in ('insert_ms', 'lookup_ms')}
            result['cases'][mode][engine] = {'samples': values, 'stats': stats}
            a, b = stats['insert_ms'], stats['lookup_ms']
            lines.append(f"| {mode} | {engine} | {a['median']:.3f} | {b['median']:.3f} | "
                         f"{a['min']:.3f}–{a['max']:.3f} | {b['min']:.3f}–{b['max']:.3f} |")
    lines += ['', '## Interpretation', '',
              'The course loop mixes transaction policies: SQLite batches its inserts implicitly, while DuckDB uses one transaction per statement. The matched transaction_loop explicitly batches both engines; transaction_executemany additionally changes the Python API. Compare those rows before attributing the difference only to engine design.', '',
              'Each lookup timing covers 1,000 statements, not one lookup. A primary key exists in both schemas, but each optimizer chooses its own access strategy; raw plans are retained. executemany still submits parameter sets and is not the same operation as a bulk COPY.', '',
              'For this small, repeated point-operation workload, use the measured matched-transaction rows to choose an engine. These in-memory results do not prove crash durability, network latency, or multi-user throughput. They do not replace Task 3’s large reporting benchmark.', '',
              'Project connection: recording one operation completion or changing one improvement-action status is closer to this boundary than scanning all shifts for a report. Keep that operational path in SQLite for the proposed local application.', '',
              '[All samples, environment and lookup plans](boundary-results.json) · [Script](boundary.py)']
    (HERE/'boundary-results.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    (HERE/'boundary-results.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print('\n'.join(lines[:12]))


if __name__ == '__main__':
    main()
