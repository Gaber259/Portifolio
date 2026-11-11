"""Execute Module 4 experiments in disposable databases and save raw evidence.

Run: python -X utf8 Module04/verify.py
Existing edge.db files are never opened, reset, or permission-modified.
"""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import sqlite3
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory

from ingest import HERE, UPSERT, create_schema, ingest_file, initialize


class Evidence:
    def __init__(self, title):
        self.lines = [title, f'Python {platform.python_version()}; SQLite {sqlite3.sqlite_version}', '']
        self.checks = 0

    def note(self, message):
        self.lines.append(str(message))

    def check(self, condition, label):
        if not condition:
            raise AssertionError(label)
        self.checks += 1
        self.note('PASS: ' + label)

    def sql(self, conn, statement, params=()):
        self.note('SQL: ' + statement.strip())
        if params:
            self.note('BOUND VALUES: ' + repr(params))
        rows = conn.execute(statement, params).fetchall()
        self.note('RESULT: ' + repr(rows))
        return rows

    def reject(self, conn, statement, params=(), *, contains, label):
        self.note(f'EXPECTED REJECTION ({label}): {statement.strip()}')
        if params:
            self.note('BOUND VALUES: ' + repr(params))
        conn.execute('SAVEPOINT rejection_test')
        try:
            try:
                conn.execute(statement, params)
            except sqlite3.Error as exc:
                self.note(f'ERROR: {type(exc).__name__}: {exc}')
                self.note('SQLITE ERROR NAME: ' + getattr(exc, 'sqlite_errorname', 'unknown'))
                self.check(contains in str(exc), label)
            else:
                raise AssertionError('Unexpectedly accepted: ' + label)
        finally:
            conn.execute('ROLLBACK TO rejection_test')
            conn.execute('RELEASE rejection_test')


def scratch(*, triggers=True, harden=False):
    conn = sqlite3.connect(':memory:', isolation_level=None)
    create_schema(conn, triggers=triggers, harden=harden)
    return conn


def acceptance():
    e = Evidence('Pod study: permissive vs constrained acceptance test')
    conn = sqlite3.connect(':memory:', isolation_level=None)
    try:
        e.sql(conn, 'CREATE TABLE t(sensor_id INTEGER, metric TEXT, value REAL)')
        for row in [(1, 'temp_c', 9000), (1, 'temp_c', 'hot'), (2, 'bogus', -500),
                    (None, None, None), (-3, '', 'unknown')]:
            e.sql(conn, 'INSERT INTO t VALUES (?, ?, ?)', row)
        rows = e.sql(conn, 'SELECT *, typeof(value) FROM t')
        e.check(len(rows) == 5, 'all five unconstrained junk rows are stored')
        e.sql(conn, '''CREATE TABLE checked(
            sensor_id INTEGER PRIMARY KEY,
            metric TEXT NOT NULL CHECK(metric IN ('temp_c','vib_rms','spindle_load')),
            value REAL NOT NULL CHECK(value BETWEEN -273.15 AND 5000)
        ) STRICT''')
        for row, text, layer in [
            ((1, 'temp_c', 9000), 'CHECK constraint failed', 'domain: impossible value'),
            ((1, 'temp_c', 'hot'), 'cannot store TEXT', 'domain/type: text into REAL'),
            ((2, 'bogus', -500), 'CHECK constraint failed', 'domain: invalid metric'),
            ((3, None, 40), 'NOT NULL', 'entity: missing metric'),
            ((4, 'temp_c', None), 'NOT NULL', 'entity: missing value')]:
            e.reject(conn, 'INSERT INTO checked VALUES (?, ?, ?)', row, contains=text, label=layer)
        e.sql(conn, "INSERT INTO checked VALUES (10, 'temp_c', 40)")
        e.reject(conn, "INSERT INTO checked VALUES (10, 'vib_rms', 1)",
                 contains='UNIQUE constraint failed', label='entity: duplicate primary key')
        e.sql(conn, "INSERT INTO checked VALUES (11, 'temp_c', '41.5')")
        converted = e.sql(conn, 'SELECT value, typeof(value) FROM checked WHERE sensor_id=11')
        e.check(converted == [(41.5, 'real')], 'STRICT accepts lossless numeric text conversion')
        e.sql(conn, "INSERT INTO checked VALUES (NULL, 'temp_c', 41)")
        e.check(conn.execute('SELECT sensor_id FROM checked WHERE value=41').fetchone()[0] is not None,
                'NULL INTEGER PRIMARY KEY generates an ID instead of failing')
        e.sql(conn, 'CREATE TABLE nullable(value REAL CHECK(value > 0)) STRICT')
        e.sql(conn, 'INSERT INTO nullable VALUES (NULL)')
        e.check(e.sql(conn, 'SELECT * FROM nullable') == [(None,)], 'CHECK alone accepts NULL')
        e.sql(conn, "INSERT INTO checked VALUES (20, 'vib_rms', -5)")
        e.note('LIMIT: global range admits negative vibration and a plausible but inaccurate temperature.')
        e.note('This scratch table has no parent relationship; referential integrity is tested in Task 1.')
    finally:
        conn.close()
    return e


def constraints():
    e = Evidence('Task 1: exact constraint errors and generated values')
    conn = scratch(triggers=False)
    insert = 'INSERT INTO reading(sensor_id, ts, value, interval_s) VALUES (?, ?, ?, ?)'
    try:
        e.sql(conn, 'SELECT * FROM sensor ORDER BY sensor_id')
        e.sql(conn, insert, (1, '2026-03-01 08:00:00', 41.5, 1))
        e.check(e.sql(conn, 'SELECT value, interval_s, energy_j FROM reading') == [(41.5, 1, 41.5)],
                'generated expression computes 41.5 * 1 = 41.5')
        cases = [
            ((1, '2026-03-01 08:00:01', 9000, 1), 'CHECK constraint failed', 'domain range'),
            ((1, '2026-03-01 08:00:02', 'hot', 1), 'cannot store TEXT', 'STRICT datatype'),
            ((99, '2026-03-01 08:00:03', 40, 1), 'FOREIGN KEY', 'referential integrity'),
            ((1, '2026-03-01 08:00:04', None, 1), 'NOT NULL', 'required reading value'),
            ((1, '2026-03-01 08:00:05', 40, 0), 'CHECK constraint failed', 'positive interval'),
            ((1, None, 40, 1), 'NOT NULL', 'required timestamp'),
            ((1, '2026-03-01 08:00:06', -273.16, 1), 'CHECK constraint failed', 'lower boundary'),
            ((1, '2026-03-01 08:00:07', 5000.01, 1), 'CHECK constraint failed', 'upper boundary')]
        for values, fragment, label in cases:
            e.reject(conn, insert, values, contains=fragment, label=label)
        e.reject(conn, "INSERT INTO sensor VALUES(3,'cnc-01','temp_c','degC')",
                 contains='UNIQUE constraint failed: sensor.machine_id, sensor.metric',
                 label='entity: unique machine/metric pair')
        e.reject(conn, "INSERT INTO sensor VALUES(1,'cnc-02','temp_c','degC')",
                 contains='UNIQUE constraint failed: sensor.sensor_id', label='primary key')
        e.reject(conn, 'DELETE FROM sensor WHERE sensor_id=1', contains='FOREIGN KEY',
                 label='referenced parent cannot be deleted')
        e.reject(conn, 'INSERT INTO reading(sensor_id,ts,value,interval_s,energy_j) VALUES(1,\'x\',40,1,999)',
                 contains='generated column', label='generated column cannot be assigned')
        for i, value in enumerate((-273.15, 5000)):
            e.sql(conn, insert, (1, f'2026-03-01 10:00:0{i}', value, 1))
        e.check(conn.execute('SELECT COUNT(*) FROM reading').fetchone() == (3,), 'both range endpoints accepted')
        e.sql(conn, insert, (1, 'not-a-date', 40, 1))
        e.note('LIMIT: TEXT timestamp alone does not validate a date; the CSV reader checks its format.')
        e.note('UNITS: temp_c times seconds is degC*s, not joules; energy_j is the course column name.')
        e.sql(conn, 'PRAGMA foreign_keys = OFF')
        e.sql(conn, insert, (99, '2026-03-01 12:00:00', 40, 1))
        e.sql(conn, 'PRAGMA foreign_keys = ON')
        violations = e.sql(conn, 'PRAGMA foreign_key_check')
        e.check(len(violations) == 1, 're-enabling foreign keys does not repair an existing orphan')
        other = sqlite3.connect(':memory:')
        try:
            e.note('New connection PRAGMA foreign_keys: ' + repr(other.execute('PRAGMA foreign_keys').fetchone()))
        finally:
            other.close()
    finally:
        conn.close()
    return e


def ingestion(folder):
    e = Evidence('Task 2: UPSERT, double CSV replay, atomic failure, and CLI')
    database = folder / 'ingestion.db'
    conn = sqlite3.connect(database, isolation_level=None)
    create_schema(conn, triggers=False)
    try:
        e.sql(conn, 'INSERT INTO reading(sensor_id,ts,value,interval_s) VALUES(1,\'2026-03-01 08:00:00\',41.5,1)')
        e.sql(conn, UPSERT, (1, '2026-03-01 08:00:00', 41.7, 1))
        e.check(e.sql(conn, 'SELECT sensor_id, ts, value FROM reading') == [(1, '2026-03-01 08:00:00', 41.7)],
                'correction keeps exactly one reading')
        first = ingest_file(database, HERE / 'readings.csv')
        before_replay = conn.execute('SELECT * FROM reading ORDER BY reading_id').fetchall()
        second = ingest_file(database, HERE / 'readings.csv')
        e.note('FIRST CSV RUN: ' + repr(first))
        e.note('SECOND CSV RUN: ' + repr(second))
        e.check(first['readings_after'] == second['readings_after'] == 6, 'double run stays at six readings')
        e.check(conn.execute('SELECT * FROM reading ORDER BY reading_id').fetchall() == before_replay,
                'replay preserves IDs and values, not just the count')
        e.sql(conn, 'SELECT sensor_id,ts,value,interval_s,energy_j FROM reading ORDER BY sensor_id,ts')
        e.reject(conn, 'INSERT INTO reading(sensor_id,ts,value,interval_s) VALUES(1,\'2026-03-01 08:00:00\',10,1)',
                 contains='UNIQUE', label='natural key rejects an unhandled duplicate')
        e.sql(conn, UPSERT, (1, '2026-03-01 08:00:00', 41.9, 5))
        e.check(conn.execute('SELECT value,interval_s FROM reading WHERE reading_id=1').fetchone() == (41.9, 1),
                'course conflict policy changes value only, retaining interval_s')
        bad_csv = folder / 'bad.csv'
        bad_csv.write_text('sensor_id,ts,value,interval_s\n1,2026-03-01 08:00:00,99,1\n99,2026-03-02 08:00:00,40,1\n', encoding='utf-8')
        snapshot = conn.execute('SELECT * FROM reading ORDER BY reading_id').fetchall()
        try:
            ingest_file(database, bad_csv)
        except sqlite3.IntegrityError as exc:
            e.note('BAD BATCH ERROR: ' + str(exc))
        else:
            raise AssertionError('Invalid foreign key was accepted by CSV ingestion')
        e.check(conn.execute('SELECT * FROM reading ORDER BY reading_id').fetchall() == snapshot,
                'failed batch rolls back the earlier correction too')
        for bad_ts, bad_value in [('not-a-date', '40'), ('2026-03-01 08:00:00', 'NaN')]:
            bad_csv.write_text(f'sensor_id,ts,value,interval_s\n1,{bad_ts},{bad_value},1\n', encoding='utf-8')
            try:
                ingest_file(database, bad_csv)
            except ValueError as exc:
                e.note('CSV VALIDATION ERROR: ' + str(exc))
                e.check(True, 'invalid timestamp or non-finite number rejected before writing')
            else:
                raise AssertionError('Bad CSV accepted')
    finally:
        conn.close()
    cli_db = folder / 'cli.db'
    command = [sys.executable, '-X', 'utf8', str(HERE / 'ingest.py'), '--db', str(cli_db)]
    for extra in [['--init'], []]:
        run = subprocess.run(command + extra, capture_output=True, text=True, encoding='utf-8', check=True)
        e.note('CLI ' + ' '.join(extra) + ': ' + run.stdout.strip())
        e.check(json.loads(run.stdout)['readings_after'] == 6, 'command-line ingestion succeeds')
    run = subprocess.run(command + ['--init'], capture_output=True, text=True, encoding='utf-8')
    e.note('REPEATED --init ERROR: ' + run.stderr.strip())
    e.check(run.returncode != 0, 'initialization refuses to overwrite an existing database')
    hardened_db = folder / 'hardened-cli.db'
    hardened_command = [sys.executable, '-X', 'utf8', str(HERE / 'ingest.py'), '--db', str(hardened_db)]
    for extra in [['--init', '--harden'], []]:
        run = subprocess.run(hardened_command + extra, capture_output=True, text=True, encoding='utf-8', check=True)
        e.note('HARDENED CLI ' + ' '.join(extra) + ': ' + run.stdout.strip())
    conn = sqlite3.connect(hardened_db)
    try:
        e.check(conn.execute('SELECT COUNT(*) FROM reading').fetchone() == (6,), 'hardened CLI replay keeps six readings')
        e.check(conn.execute('SELECT COUNT(*) FROM audit').fetchone() == (0,) and
                conn.execute('SELECT COUNT(*) FROM alarm').fetchone() == (1,), 'hardened replay adds no duplicate audit or alarm events')
        e.check(e.sql(conn, 'PRAGMA foreign_key_check') == [], 'final ingest database has no foreign-key violations')
        e.check(e.sql(conn, 'PRAGMA integrity_check') == [('ok',)], 'final ingest database passes SQLite integrity_check')
    finally:
        conn.close()
    return e


def triggers():
    e = Evidence('Task 3: course triggers, replay side effects, and optional hardening')
    conn = scratch()
    try:
        e.sql(conn, UPSERT, (2, '2026-03-01 08:00:00', 2.0, 1))
        e.sql(conn, UPSERT, (1, '2026-03-01 08:00:00', 41.5, 1))
        e.check(conn.execute('SELECT COUNT(*) FROM alarm').fetchone() == (0,), 'threshold equality and temperature do not raise vibration alarms')
        e.sql(conn, UPSERT, (2, '2026-03-01 09:00:00', 2.7, 1))
        alarm = e.sql(conn, 'SELECT * FROM alarm')
        e.check(len(alarm) == 1 and alarm[0][3] == 2.7, 'high vibration INSERT creates an alarm')
        e.sql(conn, "UPDATE reading SET value=1.4 WHERE sensor_id=2 AND ts='2026-03-01 09:00:00'")
        audit = e.sql(conn, 'SELECT * FROM audit')
        e.check(len(audit) == 1 and audit[0][2:4] == (2.7, 1.4), 'audit stores old and new values with timestamp')
        e.sql(conn, UPSERT, (2, '2026-03-01 09:00:00', 2.8, 1))
        e.check(conn.execute('SELECT COUNT(*) FROM alarm').fetchone() == (1,), 'baseline INSERT-only alarm misses the UPSERT upward crossing')
        e.sql(conn, UPSERT, (2, '2026-03-01 09:00:00', 2.8, 1))
        e.check(conn.execute('SELECT old_value,new_value FROM audit ORDER BY audit_id DESC LIMIT 1').fetchone() == (2.8, 2.8),
                'baseline logs a no-op replay as an audit update')
        conn.execute('BEGIN')
        e.sql(conn, 'UPDATE audit SET old_value=999 WHERE audit_id=1')
        e.check(conn.execute('SELECT old_value FROM audit WHERE audit_id=1').fetchone() == (999,),
                'baseline audit table is editable; trigger alone does not make it immutable')
        conn.execute('ROLLBACK')
        e.note('APPLY OPTIONAL hardening.sql')
        conn.executescript((HERE / 'hardening.sql').read_text(encoding='utf-8'))
        count = conn.execute('SELECT COUNT(*) FROM audit').fetchone()
        e.sql(conn, UPSERT, (2, '2026-03-01 09:00:00', 2.8, 1))
        e.check(conn.execute('SELECT COUNT(*) FROM audit').fetchone() == count, 'hardened no-op replay adds no audit entry')
        e.sql(conn, UPSERT, (2, '2026-03-01 09:00:00', 1.2, 1))
        e.sql(conn, UPSERT, (2, '2026-03-01 09:00:00', 2.9, 1))
        e.check(conn.execute('SELECT COUNT(*) FROM alarm').fetchone() == (2,), 'hardened UPDATE crossing adds an alarm')
        e.reject(conn, 'UPDATE audit SET old_value=0', contains='audit rows cannot be updated', label='audit UPDATE guard')
        e.reject(conn, 'DELETE FROM audit', contains='audit rows cannot be deleted', label='audit DELETE guard')
        before = tuple(conn.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in ['reading','alarm','audit'])
        conn.execute('BEGIN')
        conn.execute(UPSERT, (2, '2026-03-02 09:00:00', 3.0, 1))
        conn.execute("UPDATE reading SET value=3.1 WHERE sensor_id=2 AND ts='2026-03-02 09:00:00'")
        conn.execute('ROLLBACK')
        after = tuple(conn.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in ['reading','alarm','audit'])
        e.check(before == after, 'transaction rollback removes readings and trigger side effects together')
        e.sql(conn, 'SELECT * FROM alarm ORDER BY alarm_id')
        e.sql(conn, 'SELECT * FROM audit ORDER BY audit_id')
        e.note('LIMIT: a privileged writer can drop guards or forge INSERTs; this is not a tamper-proof audit service.')
    finally:
        conn.close()
    return e


def access(folder):
    e = Evidence('Task 4: view, file attribute/permissions, and read-only connections')
    database = folder / 'access.db'
    initialize(database)
    ingest_file(database, HERE / 'readings.csv')
    with sqlite3.connect(database) as conn:
        view = e.sql(conn, 'SELECT * FROM machine_health ORDER BY metric')
        e.check(len(view) == 2 and sum(row[3] for row in view) == 6, 'view created while writable and reports six readings')
    conn.close()
    original_mode = stat.S_IMODE(database.stat().st_mode)
    try:
        os.chmod(database, 0o444)
        e.note('EXECUTED: os.chmod(disposable_database, 0o444)')
        if os.name == 'nt':
            flag = bool(database.stat().st_file_attributes & stat.FILE_ATTRIBUTE_READONLY)
            e.check(flag, 'Windows read-only file attribute is set')
            e.note('Windows chmod changes the read-only attribute, not per-user NTFS ACLs.')
        try:
            locked = sqlite3.connect(database, isolation_level=None)
            try:
                locked.execute('DELETE FROM reading')
            finally:
                locked.close()
        except sqlite3.OperationalError as exc:
            e.note('FILE-LEVEL WRITE ERROR: ' + str(exc))
            e.check(True, 'file-level read-only setting rejects the write under this identity')
        else:
            e.note('File-level write succeeded under this identity; permissions are not enforced for this process.')
            raise AssertionError('File-level read-only proof failed')
    finally:
        os.chmod(database, original_mode)
        e.note('RESTORED original file mode/attribute in finally block')
    readonly = sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True, isolation_level=None)
    try:
        e.check(e.sql(readonly, 'SELECT COUNT(*) FROM reading') == [(6,)], 'mode=ro connection can read the restored writable file')
        e.reject(readonly, 'DELETE FROM reading', contains='readonly', label='mode=ro forbids DELETE')
        e.check(e.sql(readonly, 'SELECT COUNT(*) FROM sensor') == [(2,)], 'file reader can access base tables; a view is not a permission boundary')
    finally:
        readonly.close()
    conn = sqlite3.connect(database, isolation_level=None)
    try:
        e.sql(conn, 'PRAGMA query_only=ON')
        e.reject(conn, 'DELETE FROM reading', contains='readonly', label='query_only rejects DELETE')
        e.sql(conn, 'PRAGMA query_only=OFF')
        e.sql(conn, 'UPDATE reading SET value=value WHERE reading_id=1')
        e.check(conn.execute('SELECT COUNT(*) FROM reading').fetchone() == (6,), 'write access restored; query_only is connection-local and reversible')
        e.reject(conn, 'GRANT SELECT ON machine_health TO report_reader', contains='syntax error', label='SQLite has no server GRANT syntax')
    finally:
        conn.close()
    return e


def timing_variant():
    e = Evidence('Task 5: BEFORE vs AFTER trigger visibility and rollback')
    for timing in ['BEFORE', 'AFTER']:
        conn = scratch()
        try:
            if timing == 'BEFORE':
                conn.execute('DROP TRIGGER trg_vib_alarm')
                sql = (HERE / 'triggers.sql').read_text(encoding='utf-8')
                alarm_sql = sql[sql.index('CREATE TRIGGER trg_vib_alarm'):sql.index('CREATE TRIGGER trg_reading_audit')]
                conn.executescript(alarm_sql.replace('AFTER INSERT', 'BEFORE INSERT'))
            conn.execute('CREATE TABLE timing_trace(visible_rows INTEGER) STRICT')
            conn.executescript(f'''CREATE TRIGGER timing_probe {timing} INSERT ON reading BEGIN
                INSERT INTO timing_trace SELECT COUNT(*) FROM reading WHERE reading_id=NEW.reading_id;
            END;''')
            e.note('TIMING: ' + timing + '; explicit reading_id avoids undefined NEW.rowid before automatic ID allocation')
            e.sql(conn, "INSERT INTO reading(reading_id,sensor_id,ts,value,interval_s) VALUES(77,2,'2026-03-01 09:00:00',2.7,1)")
            expected = 0 if timing == 'BEFORE' else 1
            e.check(e.sql(conn, 'SELECT * FROM timing_trace') == [(expected,)], timing + ' row visibility')
            e.check(conn.execute('SELECT COUNT(*) FROM alarm').fetchone() == (1,), timing + ' creates one alarm for valid insert')
            e.reject(conn, "INSERT INTO reading(reading_id,sensor_id,ts,value,interval_s) VALUES(78,2,'2026-03-01 09:00:01',9000,1)",
                     contains='CHECK constraint failed', label=timing + ' invalid insertion fails')
            e.check(conn.execute('SELECT COUNT(*) FROM timing_trace').fetchone() == (1,) and
                    conn.execute('SELECT COUNT(*) FROM alarm').fetchone() == (1,), timing + ' failed statement leaves no trigger effects')
            conn.executescript(f'''CREATE TRIGGER reject_negative {timing} INSERT ON reading
                WHEN NEW.value < 0 BEGIN SELECT RAISE(ABORT, 'negative reading rejected'); END;''')
            e.reject(conn, "INSERT INTO reading(reading_id,sensor_id,ts,value,interval_s) VALUES(79,2,'2026-03-01 09:00:02',-1,1)",
                     contains='negative reading rejected', label=timing + ' trigger can explicitly reject with RAISE')
            e.check(conn.execute('SELECT COUNT(*) FROM reading').fetchone() == (1,), timing + ' RAISE rolls back inserted row')
        finally:
            conn.close()
    return e


def main():
    with TemporaryDirectory(prefix='module04-') as folder:
        evidence = {
            'acceptance-results.txt': acceptance(),
            'constraint-results.txt': constraints(),
            'ingestion-results.txt': ingestion(Path(folder)),
            'trigger-results.txt': triggers(),
            'access-results.txt': access(Path(folder)),
            'timing-variant-results.txt': timing_variant(),
        }
    summary = {'run_utc': datetime.now(timezone.utc).isoformat(), 'python': platform.python_version(),
               'sqlite': sqlite3.sqlite_version, 'platform': platform.platform(),
               'checks': {name: e.checks for name, e in evidence.items()},
               'source_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in sorted(HERE.iterdir()) if p.suffix in {'.py','.sql','.csv'}}}
    for name, e in evidence.items():
        e.note(f'COMPLETE: {e.checks} checks passed.')
        (HERE / name).write_text('\n'.join(e.lines) + '\n', encoding='utf-8')
    (HERE / 'verification.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(f"PASS: {sum(summary['checks'].values())} checks; raw evidence written beside verify.py")
    print('No existing practice database or its permissions were changed.')


if __name__ == '__main__':
    main()
