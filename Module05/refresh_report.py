"""Atomically rebuild the main report and its refresh timestamp from 3NF tables.

The optional wide experiment table is separate and is not maintained here.
"""
import argparse
import json
from pathlib import Path
import sqlite3
from time import perf_counter_ns
from lab import HERE, REPORT_SELECT


def refresh(conn):
    if conn.in_transaction:
        raise ValueError('Refresh requires a connection outside a transaction')
    start = perf_counter_ns()
    with conn:
        conn.execute('BEGIN IMMEDIATE')
        expected = conn.execute('SELECT COUNT(*) FROM job_part').fetchone()[0]
        conn.execute('DELETE FROM report_jobpart')
        conn.execute('INSERT INTO report_jobpart ' + REPORT_SELECT)
        count = conn.execute('SELECT COUNT(*) FROM report_jobpart').fetchone()[0]
        if count != expected:
            raise ValueError('Report join lost or multiplied source rows')
        changed = conn.execute("UPDATE report_meta SET rebuilt_at=strftime('%Y-%m-%dT%H:%M:%fZ','now'), source_rows=? WHERE singleton=1", (count,))
        if changed.rowcount != 1:
            raise ValueError('Refresh metadata row is missing')
    return {'report_rows': count, 'elapsed_ms': (perf_counter_ns()-start)/1_000_000,
            'rebuilt_at': conn.execute('SELECT rebuilt_at FROM report_meta WHERE singleton=1').fetchone()[0]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=HERE / 'normalize.db')
    args = parser.parse_args()
    conn = None
    try:
        conn = sqlite3.connect(args.db.resolve().as_uri() + '?mode=rw', uri=True)
        conn.execute('PRAGMA foreign_keys=ON')
        if conn.execute('PRAGMA foreign_keys').fetchone() != (1,):
            raise RuntimeError('Foreign keys could not be enabled')
        print(json.dumps(refresh(conn), indent=2))
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        parser.exit(1, f'Refresh failed: {exc}\n')
    finally:
        if conn is not None:
            conn.close()


if __name__ == '__main__':
    main()
