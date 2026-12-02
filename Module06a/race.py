"""Task 3: verified, interleaved SQLite/Parquet reporting benchmarks."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import platform
import sqlite3
from statistics import median
from time import perf_counter_ns

import duckdb
from to_parquet import sha256

HERE = Path(__file__).resolve().parent
CUTOFF = '2026-01-01'


def queries(engine, source):
    month = "strftime('%Y-%m', done_on)" if engine == 'sqlite' else "strftime(done_on, '%Y-%m')"
    return {
        'dashboard': f'''SELECT machine_id, site, technician, SUM(part_price) AS cost
            FROM {source} WHERE done_on >= ? GROUP BY machine_id, site, technician''',
        'monthly': f'''SELECT {month} AS month, machine_id,
            COUNT(*) AS job_part_rows, SUM(part_price) AS cost
            FROM {source} GROUP BY month, machine_id ORDER BY month, machine_id''',
    }


def cents(value):
    return int((Decimal(str(value)) * 100).to_integral_value())


def canonical(rows):
    return sorted(tuple(row[:-1]) + (cents(row[-1]),) for row in rows)


def digest(rows):
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def oracle(conn):
    dashboard = defaultdict(int)
    monthly = defaultdict(lambda: [0, 0])
    count = 0
    for machine, site, tech, price, day in conn.execute(
            'SELECT machine_id,site,technician,part_price,done_on FROM report_history'):
        amount = cents(price)
        if day >= CUTOFF:
            dashboard[machine, site, tech] += amount
        values = monthly[day[:7], machine]
        values[0] += 1
        values[1] += amount
        count += 1
    return count, {'dashboard': sorted((*key, value) for key, value in dashboard.items()),
                   'monthly': sorted((*key, *value) for key, value in monthly.items())}


def boundary_checks():
    sq, duck = sqlite3.connect(':memory:'), duckdb.connect(config={'threads': 1})
    try:
        for con, date_type in ((sq, 'TEXT'), (duck, 'DATE')):
            con.execute(f'CREATE TABLE report_history(machine_id TEXT,site TEXT,technician TEXT,part_price REAL,done_on {date_type})')
            con.executemany('INSERT INTO report_history VALUES(?,?,?,?,?)', [
                ('m1','A','t1',5,'2025-12-31'), ('m1','A','t1',7,'2026-01-01'),
                ('m1','A','t1',7,'2026-01-01'), ('m1','A','t1',11,'2026-02-01')])
        expected = {'dashboard': [('m1','A','t1',2500)],
                    'monthly': [('2025-12','m1',1,500),('2026-01','m1',2,1400),('2026-02','m1',1,1100)]}
        for engine, con in (('sqlite',sq),('duckdb',duck)):
            for name, sql in queries(engine, 'report_history').items():
                rows = con.execute(sql, [CUTOFF] if name == 'dashboard' else []).fetchall()
                if canonical(rows) != expected[name]:
                    raise ValueError(f'Boundary fixture failed: {engine}/{name}')
        wrong = sq.execute("SELECT strftime('2026-01-15', '%Y-%m')").fetchone()[0]
        if wrong is not None:
            raise ValueError('Recheck the recorded SQLite argument-order finding.')
        return ['Both engines match hand-calculated cutoff, month-boundary, and duplicate-row fixtures.',
                'SQLite date-first strftime returns NULL; format-first returns the intended month.',
                'Monthly COUNT(*) counts job-part rows, including repeated values.']
    finally:
        sq.close()
        duck.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', type=int, default=5)
    parser.add_argument('--threads', type=int, default=1)
    args = parser.parse_args()
    if args.runs < 3 or args.runs % 2 == 0 or args.threads < 1:
        parser.error('Use an odd number of runs >=3 and a positive thread count.')
    checks = boundary_checks()
    evidence = json.loads((HERE/'parquet-results.json').read_text(encoding='utf-8'))
    database, parquet = HERE/'history.db', HERE/'report_history.parquet'
    hashes = {p.name: sha256(p) for p in (database, parquet)}
    if hashes[database.name] != evidence['sqlite_history']['file_sha256'] or hashes[parquet.name] != evidence['parquet']['file_sha256']:
        raise ValueError('Inputs differ from the verified Task 2 files.')
    sq = sqlite3.connect(database.as_uri()+'?mode=ro', uri=True, cached_statements=0)
    duck = duckdb.connect(config={'threads': args.threads})
    try:
        count, expected = oracle(sq)
        if count != evidence['sqlite_history']['rows']:
            raise ValueError('Unexpected history row count.')
        query_sets = {'sqlite': queries('sqlite','report_history'),
                      'duckdb': queries('duckdb','read_parquet(?)')}
        connections = {'sqlite': sq, 'duckdb': duck}
        cases = {}
        for name in ('dashboard','monthly'):
            params = {'sqlite': [CUTOFF] if name == 'dashboard' else [],
                      'duckdb': [str(parquet)] + ([CUTOFF] if name == 'dashboard' else [])}
            def execute(engine):
                return connections[engine].execute(query_sets[engine][name], params[engine]).fetchall()
            for engine in connections:
                if canonical(execute(engine)) != expected[name]:
                    raise ValueError(f'Warm-up differs from independent oracle: {name}/{engine}')
            samples = {engine: [] for engine in connections}
            orders = []
            for repetition in range(args.runs):
                order = ['sqlite','duckdb'] if repetition % 2 == 0 else ['duckdb','sqlite']
                orders.append(order)
                for engine in order:
                    start = perf_counter_ns()
                    rows = execute(engine)
                    elapsed = (perf_counter_ns()-start)/1_000_000
                    if canonical(rows) != expected[name]:
                        raise ValueError(f'Timed result differs from oracle: {name}/{engine}')
                    samples[engine].append(elapsed)
            cases[name] = {'result_rows':len(expected[name]),
                           'total_cents':sum(row[-1] for row in expected[name]),
                           'result_sha256':digest(expected[name]),'execution_order':orders,
                           'sql':{e:query_sets[e][name] for e in connections},
                           'engines':{e:{'samples_ms':v,'median_ms':median(v),'min_ms':min(v),'max_ms':max(v)} for e,v in samples.items()},
                           'sqlite_over_duckdb':median(samples['sqlite'])/median(samples['duckdb'])}
        result = {'run_utc':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
                  'platform':platform.platform(),'sqlite':sqlite3.sqlite_version,'duckdb':duckdb.__version__,
                  'duckdb_threads':args.threads,'runs':args.runs,'input_rows':count,'input_sha256':hashes,
                  'sqlite_indexes':sq.execute('PRAGMA index_list(report_history)').fetchall(),
                  'cutoff':CUTOFF,'fixture_checks':checks,'cases':cases,
                  'method':'Warm local reads; one untimed warm-up per query/engine; alternate which engine runs first. Time execute+fetchall. Oracle, sorting, validation, hashes, export and conversion excluded. SQLite statement cache disabled. No ANALYZE or schema changes.',
                  'script_sha256':sha256(__file__)}
    finally:
        sq.close()
        duck.close()
    if hashes != {p.name:sha256(p) for p in (database,parquet)}:
        raise ValueError('Input files changed during the benchmark.')
    result['inputs_unchanged'] = True
    (HERE/'race-results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    lines = ['# Task 3 - SQLite and DuckDB query benchmark','',f"Run UTC: {result['run_utc']}",
             f"Python {result['python']}; SQLite {result['sqlite']}; DuckDB {result['duckdb']} ({args.threads} thread).",'',
             result['method'],'','Both engines match an independent Python integer-cent aggregation on every measured run.',
             '', '| Query | Result groups | SQLite median ms | DuckDB median ms | Ratio |',
             '| --- | ---: | ---: | ---: | ---: |']
    for name, item in cases.items():
        lines.append(f"| {name} | {item['result_rows']:,} | {item['engines']['sqlite']['median_ms']:.3f} | {item['engines']['duckdb']['median_ms']:.3f} | {item['sqlite_over_duckdb']:.2f}x |")
    lines += ['', '## All measured samples', '', '| Query / engine | Samples ms | Min-max ms |', '| --- | --- | --- |']
    for name,item in cases.items():
        for engine,v in item['engines'].items():
            lines.append(f"| {name} / {engine} | {', '.join(f'{x:.3f}' for x in v['samples_ms'])} | {v['min_ms']:.3f}-{v['max_ms']:.3f} |")
    lines += ['', '## Correctness and interpretation', '',
              '- Both queries total 21,000,000.00 on this fixture. The dashboard cutoff includes all current history rows.',
              '- Monthly COUNT(*) means job-part rows, not distinct jobs. The history contains 2,000,000 such rows.',
              "- SQLite needs strftime('%Y-%m', done_on). The course date-first expression silently returns NULL in SQLite; DuckDB uses strftime(done_on, '%Y-%m').",
              '- This compares the existing SQLite row store with the compressed Parquet path in DuckDB, including their different date representations; it does not isolate only the engine.',
              '- These warm timings exclude preparation and conversion. Ratios depend on the machine, workload, cache, storage layout, and thread setting.',
              '- A median limits outlier influence but does not eliminate measurement noise. The complete sample ranges are shown above.',
              '', '[Raw settings, SQL, samples and result hashes](race-results.json) · [Executable benchmark](race.py)',
              '', '[SQLite date-function argument order](https://www.sqlite.org/lang_datefunc.html)']
    (HERE/'race-results.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('\n'.join(lines[:14]))


if __name__ == '__main__':
    main()
