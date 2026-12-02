"""Task 1: the course's local two-writer fallback, on a disposable database."""
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import sqlite3
from tempfile import TemporaryDirectory
from time import perf_counter

HERE = Path(__file__).resolve().parent


def main():
    checks = {}
    with TemporaryDirectory(prefix='module06b-locks-') as tmp:
        path = Path(tmp)/'writers.db'
        a = sqlite3.connect(path, isolation_level=None, timeout=0.1)
        b = sqlite3.connect(path, isolation_level=None, timeout=0.1)
        try:
            a.execute('PRAGMA journal_mode=DELETE')
            a.execute('CREATE TABLE machine(machine_id INTEGER PRIMARY KEY, site TEXT NOT NULL, parts_produced INTEGER NOT NULL DEFAULT 0) STRICT')
            a.execute("INSERT INTO machine VALUES(1,'guetersloh',0)")
            a.execute("INSERT INTO machine VALUES(2,'bielefeld',0)")
            checks['explicit_insert_visible_to_other_connection'] = b.execute('SELECT COUNT(*) FROM machine').fetchone()[0] == 2
            a.execute('BEGIN IMMEDIATE')
            a.execute('UPDATE machine SET parts_produced=parts_produced+1 WHERE machine_id=1')
            checks['reader_does_not_see_uncommitted_increment'] = b.execute('SELECT parts_produced FROM machine WHERE machine_id=1').fetchone()[0] == 0
            start = perf_counter()
            try:
                b.execute('UPDATE machine SET parts_produced=parts_produced+1 WHERE machine_id=1')
            except sqlite3.OperationalError as exc:
                error = str(exc)
                checks['second_writer_busy'] = exc.sqlite_errorcode == sqlite3.SQLITE_BUSY
            else:
                raise ValueError('Expected the second writer to be blocked')
            wait_ms = (perf_counter()-start)*1000
            a.commit()
            b.execute('UPDATE machine SET parts_produced=parts_produced+1 WHERE machine_id=1')
            checks['retry_after_commit_preserves_both_increments'] = b.execute('SELECT parts_produced FROM machine WHERE machine_id=1').fetchone()[0] == 2
            a.execute('BEGIN IMMEDIATE')
            a.execute('UPDATE machine SET parts_produced=100 WHERE machine_id=1')
            a.rollback()
            checks['rollback_preserves_committed_value'] = b.execute('SELECT parts_produced FROM machine WHERE machine_id=1').fetchone()[0] == 2
            a.execute('UPDATE machine SET parts_produced=0 WHERE machine_id=1')
            old_a = a.execute('SELECT parts_produced FROM machine WHERE machine_id=1').fetchone()[0]
            old_b = b.execute('SELECT parts_produced FROM machine WHERE machine_id=1').fetchone()[0]
            a.execute('UPDATE machine SET parts_produced=? WHERE machine_id=1', [old_a+1])
            b.execute('UPDATE machine SET parts_produced=? WHERE machine_id=1', [old_b+1])
            lost = b.execute('SELECT parts_produced FROM machine WHERE machine_id=1').fetchone()[0]
            checks['stale_application_read_modify_write_loses_increment'] = lost == 1
            a.execute('UPDATE machine SET parts_produced=0 WHERE machine_id=1')
            for con in (a, b):
                con.execute('UPDATE machine SET parts_produced=parts_produced+1 WHERE machine_id=1')
            checks['two_atomic_increments_produce_two'] = a.execute('SELECT parts_produced FROM machine WHERE machine_id=1').fetchone()[0] == 2
        finally:
            a.close()
            b.close()
        reopened = sqlite3.connect(path)
        try:
            checks['committed_value_survives_normal_reopen'] = reopened.execute('SELECT parts_produced FROM machine WHERE machine_id=1').fetchone()[0] == 2
        finally:
            reopened.close()
    if not all(checks.values()):
        raise ValueError(checks)
    result = {'run_utc': datetime.now(timezone.utc).isoformat(), 'python': platform.python_version(),
              'sqlite': sqlite3.sqlite_version, 'journal_mode': 'DELETE', 'busy_timeout_ms': 100,
              'observed_wait_ms': wait_ms, 'second_writer_error': error, 'checks': checks,
              'scope': 'Two connections to one disposable local file. Controlled overlapping transactions, '
                       'not two browser clients. No PostgreSQL access, server outage, or power-loss test was performed.'}
    (HERE/'concurrency-results.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
