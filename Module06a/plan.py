"""Task 4: capture and verify plans for the exact Task 3 reporting queries."""

from datetime import datetime, timezone
import json
import platform
import sqlite3

import duckdb

from race import HERE, CUTOFF, canonical, digest, queries
from to_parquet import sha256


def operators(nodes):
    """Walk the DuckDB 2.0 JSON profile without parsing the rendered diagram."""
    for node in nodes:
        yield node
        yield from operators(node.get('children', []))


def main():
    evidence_path = HERE / 'race-results.json'
    evidence = json.loads(evidence_path.read_text(encoding='utf-8'))
    database, parquet = HERE / 'history.db', HERE / 'report_history.parquet'
    protected = [database, parquet, evidence_path, HERE / 'race-results.md']
    before = {p.name: sha256(p) for p in protected}
    for path in (database, parquet):
        if before[path.name] != evidence['input_sha256'][path.name]:
            raise ValueError(f'{path.name} differs from the Task 3 input.')
    sq = sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)
    duck = duckdb.connect(config={'threads': evidence['duckdb_threads']})
    records, sqlite_text, duck_text = {}, [], []
    try:
        schema = [row[0] for row in duck.execute(
            'DESCRIBE SELECT * FROM read_parquet(?)', [str(parquet)]).fetchall()]
        sets = {'sqlite': queries('sqlite', 'report_history'),
                'duckdb': queries('duckdb', 'read_parquet(?)')}
        for name in ('dashboard', 'monthly', 'select_all'):
            sql = ('SELECT * FROM read_parquet(?)' if name == 'select_all'
                   else sets['duckdb'][name])
            params = [str(parquet)] + ([CUTOFF] if name == 'dashboard' else [])
            record = {'duckdb_sql': sql, 'duckdb_parameters': params}
            if name != 'select_all':
                sq_sql = sets['sqlite'][name]
                sq_params = [CUTOFF] if name == 'dashboard' else []
                plan = sq.execute('EXPLAIN QUERY PLAN ' + sq_sql, sq_params).fetchall()
                record['sqlite_sql'] = sq_sql
                record['sqlite_parameters'] = sq_params
                record['sqlite_plan'] = plan
                sqlite_text.extend([f'--- {name} ---', sq_sql,
                                    'Parameters: ' + repr(sq_params),
                                    *(' | '.join(map(str, row)) for row in plan), ''])
                verified = {}
                for engine, con, statement, bound in (
                    ('sqlite', sq, sq_sql, sq_params), ('duckdb', duck, sql, params)
                ):
                    rows = canonical(con.execute(statement, bound).fetchall())
                    verified[engine] = digest(rows)
                    if (len(rows) != evidence['cases'][name]['result_rows'] or
                            verified[engine] != evidence['cases'][name]['result_sha256']):
                        raise ValueError(f'{name}/{engine}: result changed since Task 3.')
                record['verified_result_sha256'] = verified
            # Two executions: text is convenient to read; JSON retains precise timings.
            rendered = duck.execute('EXPLAIN ANALYZE ' + sql, params).fetchone()[1]
            profile = json.loads(duck.execute(
                'EXPLAIN (ANALYZE, FORMAT JSON) ' + sql, params).fetchone()[1])
            nodes = list(operators(profile['operator']))
            scans = [n for n in nodes if n['type'] == 'TABLE_SCAN']
            if len(scans) != 1 or scans[0]['intermediate_rows'] != evidence['input_rows']:
                raise ValueError(f'{name}: unexpected scan or row count; inspect the plan.')
            projections = scans[0]['extra_info']['Projections']
            expected_columns = {
                'dashboard': ['machine_id', 'site', 'technician', 'part_price'],
                'monthly': ['done_on', 'machine_id', 'part_price'],
                'select_all': schema,
            }[name]
            if set(projections) != set(expected_columns):
                raise ValueError(f'{name}: projections changed; revisit the interpretation.')
            if name != 'select_all':
                groups = [n for n in nodes if n['type'] == 'HASH_GROUP_BY']
                if len(groups) != 1 or groups[0]['intermediate_rows'] != evidence['cases'][name]['result_rows']:
                    raise ValueError(f'{name}: unexpected grouping cardinality.')
            work = [n for n in nodes if n['type'] not in ('RESULT_COLLECTOR', 'EXPLAIN_ANALYZE')]
            dominant = max(work, key=lambda n: n['timing'])
            record.update({'duckdb_profile': profile, 'projected_columns': projections,
                           'dominant_operator': dominant['type'],
                           'dominant_operator_ms': dominant['timing'] * 1000,
                           'operators': [{'type': n['type'], 'output_rows': n['intermediate_rows'],
                                          'time_ms': n['timing'] * 1000,
                                          'details': n['extra_info']} for n in work]})
            records[name] = record
            duck_text.extend([f'--- {name} ---', sql, 'Parameters: ' + repr(params), rendered, ''])
        indexes = sq.execute('PRAGMA index_list(report_history)').fetchall()
    finally:
        sq.close()
        duck.close()
    if before != {p.name: sha256(p) for p in protected}:
        raise ValueError('Inputs or Task 3 evidence changed during plan inspection.')
    result = {'run_utc': datetime.now(timezone.utc).isoformat(),
              'python': platform.python_version(), 'sqlite': sqlite3.sqlite_version,
              'duckdb': duckdb.__version__, 'duckdb_threads': evidence['duckdb_threads'],
              'schema_columns': schema, 'sqlite_indexes': indexes, 'cases': records,
              'protected_file_sha256': before, 'protected_files_unchanged': True,
              'script_sha256': sha256(__file__),
              'method': 'Exact Task 3 SQL and parameters; reporting results checked against Task 3 hashes. '
                        'Text and JSON EXPLAIN ANALYZE are separate executions, not a timing pair or repeated benchmark. '
                        'SELECT * is executed by EXPLAIN ANALYZE without transferring two million result rows to Python. '
                        'Interpretation targets the recorded DuckDB 2.0 profile format.'}
    (HERE / 'plan-results.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    (HERE / 'sqlite-plans.txt').write_text('\n'.join(sqlite_text), encoding='utf-8')
    (HERE / 'duckdb-plans.txt').write_text('\n'.join(duck_text), encoding='utf-8')
    for name, record in records.items():
        print(f"{name}: {len(record['projected_columns'])} projected columns; "
              f"largest operator {record['dominant_operator']} {record['dominant_operator_ms']:.3f} ms")
        for node in record['operators']:
            print(f"  {node['type']}: {node['output_rows']:,} rows, {node['time_ms']:.3f} ms")
    print('Reporting results match Task 3; input files and Task 3 evidence unchanged.')


if __name__ == '__main__':
    main()
