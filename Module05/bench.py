"""Warm-cache read, committed-update, storage, and optional DuckDB benchmarks.

All databases and CSV interchange files are disposable. Existing normalize.db
is never opened. Run: python -X utf8 Module05/bench.py
"""
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import sqlite3
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from lab import HERE, build, connect, digest, named_queries, oracle
from refresh_report import refresh


def compare(conn, queries, expected, *, duck=False):
    results = {}
    for name, sql in queries.items():
        prefix = 'EXPLAIN ' if duck else 'EXPLAIN QUERY PLAN '
        plan = conn.execute(prefix + sql).fetchall()
        warm = conn.execute(sql).fetchall()
        assert sorted(warm) == expected, name
        results[name] = {'plan':plan, 'samples_ms':[], 'rows':len(warm), 'total':sum(row[-1] for row in warm),
                         'result_sha256':digest(warm)}
    names = list(queries)
    order_log = []
    for i in range(5):
        order = names if i % 2 == 0 else names[::-1]
        order_log.append(order)
        for name in order:
            start = perf_counter_ns()
            rows = conn.execute(queries[name]).fetchall()
            ms = (perf_counter_ns()-start)/1_000_000
            assert sorted(rows) == expected, name
            results[name]['samples_ms'].append(ms)
    for row in results.values():
        row['median_ms'] = median(row['samples_ms'])
    return {'cases':results,'order':order_log}


def writes(conn):
    # Restore each state outside the timer, so every measured update changes data.
    result = {name:{'samples_ms':[], 'rows_changed':[]} for name in ['machine','report_jobpart']}
    for i in range(5):
        for table in (['machine','report_jobpart'] if i % 2 == 0 else ['report_jobpart','machine']):
            before = conn.execute(f"SELECT DISTINCT site FROM {table} WHERE machine_id='cnc-02'").fetchall()
            assert before == [('Gütersloh',)]
            start = perf_counter_ns()
            with conn:
                changed = conn.execute(f"UPDATE {table} SET site='Bielefeld' WHERE machine_id='cnc-02'").rowcount
            elapsed = (perf_counter_ns()-start)/1_000_000
            assert changed == (1 if table == 'machine' else 4000)
            result[table]['samples_ms'].append(elapsed)
            result[table]['rows_changed'].append(changed)
            with conn:
                conn.execute(f"UPDATE {table} SET site='Gütersloh' WHERE machine_id='cnc-02'")
    for row in result.values():
        row['median_ms'] = median(row['samples_ms'])
    return result


def storage(conn):
    try:
        objects = dict(conn.execute('SELECT name,SUM(pgsize) FROM dbstat GROUP BY name').fetchall())
    except sqlite3.OperationalError as exc:
        return {'available':False,'reason':str(exc)}
    def total(tables):
        indexes = [row[1] for t in tables for row in conn.execute(f'PRAGMA index_list({t})')]
        return {'table_bytes':sum(objects[t] for t in tables),
                'index_bytes':sum(objects.get(i,0) for i in indexes), 'indexes':indexes,
                'total_bytes':sum(objects[t] for t in tables)+sum(objects.get(i,0) for i in indexes)}
    return {'available':True,'objects':objects,'normalized':total(['machine','part','job','job_part']),
            'report':total(['report_jobpart']), 'report_metadata_bytes':objects['report_meta'],
            'page_count':conn.execute('PRAGMA page_count').fetchone()[0],
            'freelist_count':conn.execute('PRAGMA freelist_count').fetchone()[0]}


def duckdb_comparison(sqlite_conn, folder, queries, expected):
    try:
        import duckdb
    except ImportError:
        return {'available':False,'reason':'DuckDB not installed; core SQLite work still executed.'}
    schemas = {
        'machine':{'machine_id':'VARCHAR','site':'VARCHAR'},
        'part':{'part_no':'VARCHAR','part_price':'DOUBLE'},
        'job':{'job_id':'BIGINT','machine_id':'VARCHAR','technician':'VARCHAR','done_on':'VARCHAR'},
        'job_part':{'job_id':'BIGINT','part_no':'VARCHAR'},
        'report_jobpart':{'job_id':'BIGINT','machine_id':'VARCHAR','site':'VARCHAR','technician':'VARCHAR',
                          'part_no':'VARCHAR','part_price':'DOUBLE','done_on':'VARCHAR'},
    }
    engine = duckdb.connect(str(folder / 'comparison.duckdb'), config={'threads':1})
    try:
        counts = {}
        for table, columns in schemas.items():
            csv_path = folder / (table + '.csv')
            with csv_path.open('w',newline='',encoding='utf-8') as handle:
                writer = csv.writer(handle)
                writer.writerow(columns)
                cursor = sqlite_conn.execute(f'SELECT {",".join(columns)} FROM {table}')
                while batch := cursor.fetchmany(10000):
                    writer.writerows(batch)
            engine.execute(f'CREATE TABLE {table} AS SELECT * FROM read_csv(?,header=true,columns={columns!r})', [str(csv_path)])
            counts[table] = engine.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
            assert counts[table] == sqlite_conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
        return {'available':True,'version':duckdb.__version__,'threads':1,'counts':counts,
                'comparison':compare(engine,queries,expected,duck=True)}
    finally:
        engine.close()


def render(result):
    env = result['environment']
    out = ['# Module 5 — measured trade-offs','',
           f"Run (UTC): {env['run_utc']}. Python {env['python']}; SQLite {env['sqlite']}.",
           f"Platform: {env['platform']}",'',
           'Fresh on-disk SQLite database; one connection; no ANALYZE. Statement cache disabled.',
           'Each read pair receives one untimed warm-up per query, then five alternating timed runs.',
           'Times include execute and fetching all result rows; correctness checks are outside the timer.',
           'The two pairs have separate normalized measurements to limit comparison-order effects.',
           'These are warm local measurements, not the production story’s 40-second query.','',
           '## Data and correctness','',f"Counts: `{result['counts']}`.",
           'Every base query matches the independent Python oracle: **350 rows, total 722,610.00**.',
           'The cutoff is 2026-03-01 inclusive. This fixture ends on 2026-03-31; it is not a rolling 90-day query.','',
           '## Dashboard reads','',
           '| Paired experiment | Design | Median ms | All five samples (ms) |',
           '| --- | --- | ---: | --- |']
    for name in ['indexed','no_index']:
        for design, entry in result['reads'][name]['cases'].items():
            out.append(f"| {name} | {design} | {entry['median_ms']:.3f} | " + ', '.join(f'{n:.3f}' for n in entry['samples_ms']) + ' |')
    out += ['', '## One site change — writes','',
            'Each sample starts with Gütersloh, sets Bielefeld, and commits; restoration is outside the timer.',
            'The report’s machine index is present here. Input, row counts, and final values are verified.', '',
            '| Table | Rows changed per sample | Median ms, including commit | Five samples (ms) |',
            '| --- | ---: | ---: | --- |']
    for table, entry in result['writes'].items():
        out.append(f"| {table} | {entry['rows_changed'][0]:,} | {entry['median_ms']:.3f} | " + ', '.join(f'{n:.3f}' for n in entry['samples_ms']) + ' |')
    out += ['', '## Storage','']
    s = result['storage_indexed']
    if s['available']:
        out += ['`dbstat` allocated B-tree pages; 1 KiB = 1,024 bytes. Indexes are shown separately.', '',
                '| Design | Table KiB | Index KiB | Table + index KiB |', '| --- | ---: | ---: | ---: |']
        for label, entry in [('3NF tables',s['normalized']),('Report with index',s['report']),('Report without index',result['storage_no_index']['report'])]:
            out.append(f"| {label} | {entry['table_bytes']/1024:.1f} | {entry['index_bytes']/1024:.1f} | {entry['total_bytes']/1024:.1f} |")
        out += ['',f"The report's refresh metadata adds {s['report_metadata_bytes']/1024:.1f} KiB.",
                'The original flat staging table, other designs, schema pages, and free pages are excluded from each design total.',
                'Whole-file size cannot be attributed to one design because all designs coexist in this experiment.',
                'Dropping an index frees pages for reuse; it does not necessarily shrink the database file.']
    else:
        out += ['dbstat unavailable: ' + s['reason'], 'Rows changed remain valid evidence; no storage number is invented.']
    out += ['', '## Full report refresh','',
            f"Without the report index, rebuilding 200,000 rows and committing took a median **{result['refresh']['median_ms']:.3f} ms** across five runs.",
            'The metadata timestamp and row count update in the same transaction. This recurring work belongs in the design decision.', '',
            '## Optional six-table comparison','',
            'Both wide queries return 3,500 groups and total 722,610.00. The wide report has no secondary index.',
            'Both narrow and wide no-index report cases are available, so dropping an index is not confused with adding dimensions.',
            'The wider experiment also changes grouping grain and row width; it is not a pure isolation of join count.','',
            '| Design | Median ms | Rows |', '| --- | ---: | ---: |']
    for name, entry in result['reads']['extended']['cases'].items():
        out.append(f"| {name} | {entry['median_ms']:.3f} | {entry['rows']} |")
    out += ['', '## Optional DuckDB comparison','']
    d = result['duckdb']
    if d['available']:
        out += [f"DuckDB {d['version']}, {d['threads']} thread; same source rows loaded through typed CSV interchange.",
                'Import and CSV export are outside the read timer. No DuckDB secondary indexes are created.',
                'Five alternating runs follow an untimed warm-up for each design; all rows match the same Python oracle.','',
                '| Design | Median ms | Rows |', '| --- | ---: | ---: |']
        for name, entry in d['comparison']['cases'].items():
            out.append(f"| {name} | {entry['median_ms']:.3f} | {entry['rows']} |")
    else:
        out += [d['reason']]
    out += ['', '## Reproduction and raw evidence','',
            '- [Benchmark script](bench.py) and [SQL](queries.sql).',
            '- [All timings, plans, object sizes, settings, and result hashes](benchmark-results.json).',
            '- [SQLite plans](query-plans.txt) and [DuckDB plans](duckdb-plans.txt).','']
    return '\n'.join(out)


def main():
    q = named_queries()
    expected = oracle()
    with TemporaryDirectory(prefix='module05-bench-') as directory:
        folder = Path(directory)
        conn = connect(folder / 'benchmark.db')
        try:
            counts = build(conn)
            result = {'environment':{'run_utc':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
                       'sqlite':sqlite3.sqlite_version,'platform':platform.platform(),'samples':5,
                       'settings':{p:conn.execute('PRAGMA '+p).fetchone()[0] for p in ['foreign_keys','journal_mode','synchronous','cache_size','temp_store','page_size','automatic_index']}},
                      'counts':counts,'reads':{}}
            pair = {'normalized':q['normalized'],'report':q['report']}
            result['reads']['indexed'] = compare(conn,pair,expected)
            result['storage_indexed'] = storage(conn)
            result['writes'] = writes(conn)
            conn.execute('DROP INDEX ix_report_machine')
            conn.commit()
            result['reads']['no_index'] = compare(conn,pair,expected)
            result['storage_no_index'] = storage(conn)
            rebuilds = [refresh(conn) for _ in range(5)]
            assert all(r['report_rows']==200000 for r in rebuilds)
            assert sorted(conn.execute(q['report']).fetchall()) == expected
            result['refresh'] = {'samples':rebuilds,'median_ms':median(r['elapsed_ms'] for r in rebuilds)}
            conn.executescript((HERE / 'extended.sql').read_text(encoding='utf-8'))
            wide = sorted(conn.execute(q['extended_normalized']).fetchall())
            assert len(wide)==3500 and sum(r[-1] for r in wide)==722610.0
            # Collapse vendors back to the original grain as an extra consistency check.
            grouped = {}
            for machine,site,region,tech,vendor,cost in wide:
                key = (machine,site,tech)
                grouped[key] = grouped.get(key,0)+cost
            assert sorted((*key,value) for key,value in grouped.items()) == expected
            result['reads']['extended'] = compare(conn,{'six_table':q['extended_normalized'],'wide_report':q['extended_report']},wide)
            result['duckdb'] = duckdb_comparison(conn,folder,pair,expected)
        finally:
            conn.close()
    (HERE / 'benchmark-results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    raw = []
    for group, comparison in result['reads'].items():
        for name, entry in comparison['cases'].items():
            raw += [f'[{group}/{name}]','id|parent|aux|detail']
            raw.extend('|'.join(map(str,row)) for row in entry['plan'])
            raw.append('')
    (HERE / 'query-plans.txt').write_text('\n'.join(raw),encoding='utf-8')
    duck_plans = []
    if result['duckdb']['available']:
        for name, entry in result['duckdb']['comparison']['cases'].items():
            duck_plans += ['['+name+']']
            duck_plans.extend('\n'.join(map(str,row)) for row in entry['plan'])
    else:
        duck_plans.append(result['duckdb']['reason'])
    (HERE / 'duckdb-plans.txt').write_text('\n'.join(duck_plans)+'\n',encoding='utf-8')
    (HERE / 'benchmark-results.md').write_text(render(result),encoding='utf-8')
    print('PASS: all read results, update counts, refreshes, and extended totals verified')
    print('DuckDB comparison:', result['duckdb']['available'])
    print('Results:', HERE / 'benchmark-results.md')


if __name__ == '__main__':
    main()
