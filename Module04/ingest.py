"""CSV ingestion with bound UPSERT parameters and one transaction per file.

First run: python Module04/ingest.py --init
Replay:    python Module04/ingest.py
An existing database is never reset. --harden is an optional initialization mode.
"""

import argparse
import csv
from datetime import datetime
import json
import math
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent
UPSERT = (HERE / 'upsert.sql').read_text(encoding='utf-8')
HEADERS = ['sensor_id', 'ts', 'value', 'interval_s']


def create_schema(conn, *, triggers=True, harden=False):
    if sqlite3.sqlite_version_info < (3, 37, 0):
        raise RuntimeError('SQLite 3.37 or newer is required for STRICT tables')
    if conn.in_transaction:
        raise RuntimeError('Initialize outside a transaction so foreign_keys can be enabled')
    conn.executescript((HERE / 'setup.sql').read_text(encoding='utf-8'))
    assert conn.execute('PRAGMA foreign_keys').fetchone() == (1,)
    conn.executescript((HERE / 'replay-key.sql').read_text(encoding='utf-8'))
    conn.executemany('INSERT INTO sensor VALUES (?, ?, ?, ?)', [
        (1, 'cnc-01', 'temp_c', 'degC'), (2, 'cnc-01', 'vib_rms', 'mm/s')])
    conn.commit()
    if triggers:
        conn.executescript((HERE / 'triggers.sql').read_text(encoding='utf-8'))
    if harden:
        if not triggers:
            raise ValueError('Hardening requires the baseline triggers')
        conn.executescript((HERE / 'hardening.sql').read_text(encoding='utf-8'))
    conn.executescript((HERE / 'health.sql').read_text(encoding='utf-8'))


def initialize(path, *, harden=False):
    path = Path(path).resolve()
    # Exclusive creation protects an existing practice database from replacement.
    with path.open('xb'):
        pass
    try:
        with sqlite3.connect(path) as conn:
            create_schema(conn, harden=harden)
        conn.close()
    except Exception:
        if 'conn' in locals():
            conn.close()
        path.unlink()  # Only the empty/new file exclusively created above.
        raise


def read_csv(path):
    rows = []
    with Path(path).open(newline='', encoding='utf-8-sig') as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != HEADERS:
            raise ValueError(f'CSV headers must be {HEADERS}')
        for line, record in enumerate(reader, 2):
            try:
                if None in record or any(value is None for value in record.values()):
                    raise ValueError('wrong number of columns')
                sensor_id = int(record['sensor_id'])
                interval = int(record['interval_s'])
                value = float(record['value'])
                if not math.isfinite(value):
                    raise ValueError('value must be finite')
                ts = record['ts']
                parsed = datetime.strptime(ts, '%Y-%m-%d %H:%M:%S')
                if parsed.strftime('%Y-%m-%d %H:%M:%S') != ts:
                    raise ValueError('timestamp must use YYYY-MM-DD HH:MM:SS')
                rows.append((sensor_id, ts, value, interval))
            except (ValueError, TypeError) as exc:
                raise ValueError(f'CSV line {line}: {exc}') from exc
    return rows


def ingest_file(database, csv_path):
    rows = read_csv(csv_path)
    uri = Path(database).resolve().as_uri() + '?mode=rw'
    conn = sqlite3.connect(uri, uri=True)
    try:
        conn.execute('PRAGMA foreign_keys = ON')
        if conn.execute('PRAGMA foreign_keys').fetchone() != (1,):
            raise RuntimeError('Foreign keys are not enabled')
        before = conn.execute('SELECT COUNT(*) FROM reading').fetchone()[0]
        with conn:
            conn.executemany(UPSERT, rows)
        after = conn.execute('SELECT COUNT(*) FROM reading').fetchone()[0]
        return {'csv_rows': len(rows), 'readings_before': before, 'readings_after': after,
                'foreign_keys': 1}
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=HERE / 'edge.db')
    parser.add_argument('--csv', type=Path, default=HERE / 'readings.csv')
    parser.add_argument('--init', action='store_true', help='create a new database, never overwrite')
    parser.add_argument('--harden', action='store_true', help='apply optional hardening during --init')
    args = parser.parse_args()
    if args.harden and not args.init:
        parser.error('--harden must be used with --init')
    try:
        if args.init:
            initialize(args.db, harden=args.harden)
        print(json.dumps(ingest_file(args.db, args.csv), indent=2))
    except FileExistsError:
        parser.exit(1, 'Ingestion failed: database already exists; omit --init or choose a new --db path.\n')
    except (OSError, ValueError, sqlite3.Error, RuntimeError) as exc:
        parser.exit(1, f'Ingestion failed: {exc}\n')


if __name__ == '__main__':
    main()
