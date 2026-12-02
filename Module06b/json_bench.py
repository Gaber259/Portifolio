"""Task 2: JSON shape, exact expression indexes, and constraint limits."""
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import sqlite3

HERE = Path(__file__).resolve().parent


def main():
    rows = [('cnc-01', {'vendor':'Siemens','firmware':'4.2','calibrated':'2026-01-10'}),
            ('cnc-02', {'vendor':'Fanuc','firmware':'3.9'}),
            ('molder-07', {'vendor':'Arburg','firmware':'8.1','calibrated':'2025-11-02','nozzle_mm':2.5})]
    rows += [(f'device-{i:04d}', {'vendor':('Siemens','Fanuc','Arburg')[i%3],
                                'firmware':f'{i%5}.{i%10}'}) for i in range(4,1001)]
    con = sqlite3.connect(':memory:', cached_statements=0)
    checks = {}
    try:
        con.execute('CREATE TABLE device(device_id INTEGER PRIMARY KEY, name TEXT NOT NULL, meta TEXT NOT NULL CHECK(json_valid(meta))) STRICT')
        con.executemany('INSERT INTO device(name,meta) VALUES(?,?)', [(n,json.dumps(m)) for n,m in rows])
        con.commit()
        con.execute("CREATE INDEX ix_device_vendor ON device(json_extract(meta, '$.vendor'))")
        statements = {
            'indexed_extract': "SELECT name FROM device WHERE json_extract(meta, '$.vendor') = ?",
            'shorthand_scan': "SELECT name FROM device WHERE meta ->> 'vendor' = ?",
        }
        expected = sorted((n,) for n,m in rows if m['vendor'] == 'Fanuc')
        plans = {}
        for key, sql in statements.items():
            actual = sorted(con.execute(sql, ['Fanuc']).fetchall())
            checks[key+'_matches_python'] = actual == expected
            plans[key] = con.execute('EXPLAIN QUERY PLAN '+sql, ['Fanuc']).fetchall()
        checks['extract_uses_index'] = any('USING INDEX ix_device_vendor' in r[3] for r in plans['indexed_extract'])
        checks['shorthand_scans'] = any('SCAN device' in r[3] for r in plans['shorthand_scan'])
        extracted = con.execute("SELECT name,json_extract(meta,'$.vendor') FROM device ORDER BY device_id LIMIT 5").fetchall()
        firmware = con.execute("SELECT name,meta ->> '$.firmware' FROM device ORDER BY device_id LIMIT 5").fetchall()
        each = con.execute("SELECT j.key,j.value FROM device d,json_each(d.meta) j WHERE d.name='cnc-01'").fetchall()
        checks['json_each_reconstructs_object'] = dict(each) == rows[0][1]
        checks['scalar_firmware_matches'] = firmware == [(n,m['firmware']) for n,m in rows[:5]]
        checks['missing_path_is_sql_null'] = con.execute("SELECT json_extract(meta,'$.calibrated') FROM device WHERE name='cnc-02'").fetchone()[0] is None
        errors = {}
        for label, bad in [('malformed','{broken'),('null',None)]:
            try:
                con.execute('INSERT INTO device(name,meta) VALUES(?,?)', ['bad',bad])
            except sqlite3.IntegrityError as exc:
                errors[label] = str(exc)
                checks[label+'_rejected'] = True
            else:
                raise ValueError(f'{label} should have failed')
        con.rollback()
        con.execute('SAVEPOINT shapes')
        con.execute("INSERT INTO device(name,meta) VALUES('scalar','42')")
        checks['valid_json_scalar_is_allowed_by_baseline'] = con.execute("SELECT json_type(meta) FROM device WHERE name='scalar'").fetchone()[0] == 'integer'
        con.execute("UPDATE device SET meta=json_set(meta,'$.calibrated','2026-12-01') WHERE name='cnc-02'")
        checks['new_field_without_ddl'] = con.execute("SELECT json_extract(meta,'$.calibrated') FROM device WHERE name='cnc-02'").fetchone()[0] == '2026-12-01'
        con.execute("UPDATE device SET meta=json_set(meta,'$.vendor','Fanuc') WHERE name='cnc-01'")
        checks['expression_index_tracks_changed_document'] = sorted(con.execute(statements['indexed_extract'],['Fanuc']).fetchall()) == sorted(expected+[('cnc-01',)])
        con.execute('ROLLBACK TO shapes')
        con.execute('RELEASE shapes')
        checks['fixture_restored'] = con.execute('SELECT COUNT(*) FROM device').fetchone()[0] == 1000 and sorted(con.execute(statements['indexed_extract'],['Fanuc']).fetchall()) == expected
    finally:
        con.close()
    if not all(checks.values()):
        raise ValueError(checks)
    result = {'run_utc':datetime.now(timezone.utc).isoformat(), 'python':platform.python_version(),
              'sqlite':sqlite3.sqlite_version, 'device_rows':len(rows), 'fanuc_rows':len(expected),
              'queries':statements, 'plans':plans, 'path_sample':extracted, 'firmware_sample':firmware,
              'json_each':each, 'rejected_inputs':errors, 'checks':checks}
    (HERE/'json-results.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    lines = ['JSON expression-index experiment: 1,000 devices', f'Both queries match all {len(expected)} Fanuc names from Python.', '']
    for key,sql in statements.items():
        lines += [key,sql,*(' | '.join(map(str,row)) for row in plans[key]),'']
    lines += [f'{len(checks)} checks passed.', 'json_valid accepts JSON syntax, including scalar 42; it does not enforce an object schema.']
    (HERE/'json-output.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
