"""Shared setup and validation for the normalization experiments."""

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
import sqlite3

HERE = Path(__file__).resolve().parent
TABLES = ('flat_jobpart', 'machine', 'part', 'job', 'job_part', 'report_jobpart')
REPORT_SELECT = (HERE / 'report-select.sql').read_text(encoding='utf-8').strip().rstrip(';')


def named_queries(filename='queries.sql'):
    parts = re.split(r'^-- name: (\w+)\s*$', (HERE / filename).read_text(encoding='utf-8'), flags=re.M)
    return {parts[i]: parts[i+1].strip() for i in range(1, len(parts), 2)}


def connect(path):
    conn = sqlite3.connect(path, cached_statements=0)
    conn.execute('PRAGMA foreign_keys=ON')
    assert conn.execute('PRAGMA foreign_keys').fetchone() == (1,)
    return conn


def preflight(conn):
    checks = {
        'missing value': 'SELECT 1 FROM flat_jobpart WHERE job_id IS NULL OR machine_id IS NULL OR site IS NULL OR technician IS NULL OR part_no IS NULL OR part_price IS NULL OR done_on IS NULL LIMIT 1',
        'duplicate job/part key': 'SELECT job_id,part_no FROM flat_jobpart GROUP BY job_id,part_no HAVING COUNT(*) > 1 LIMIT 1',
        'machine -> site violated': 'SELECT machine_id FROM flat_jobpart GROUP BY machine_id HAVING COUNT(DISTINCT site)>1 LIMIT 1',
        'part -> price violated': 'SELECT part_no FROM flat_jobpart GROUP BY part_no HAVING COUNT(DISTINCT part_price)>1 LIMIT 1',
        'job attributes conflict': 'SELECT job_id FROM flat_jobpart GROUP BY job_id HAVING COUNT(DISTINCT machine_id)>1 OR COUNT(DISTINCT technician)>1 OR COUNT(DISTINCT done_on)>1 LIMIT 1',
    }
    for label, sql in checks.items():
        if conn.execute(sql).fetchone() is not None:
            raise ValueError(label)
    for (text_price,) in conn.execute('SELECT DISTINCT part_price FROM flat_jobpart'):
        try:
            value = Decimal(text_price)
        except InvalidOperation as exc:
            raise ValueError('invalid price text') from exc
        if not value.is_finite() or value < 0:
            raise ValueError('invalid price text')


def build(conn):
    conn.executescript((HERE / 'setup.sql').read_text(encoding='utf-8'))
    preflight(conn)
    try:
        conn.executescript((HERE / 'normalize.sql').read_text(encoding='utf-8'))
    except Exception:
        conn.rollback()
        raise
    conn.execute('CREATE TABLE report_jobpart AS ' + REPORT_SELECT)
    conn.execute('CREATE INDEX ix_report_machine ON report_jobpart(machine_id)')
    conn.execute('''CREATE TABLE report_meta(
        singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        rebuilt_at TEXT NOT NULL, source_rows INTEGER NOT NULL)''')
    conn.execute("INSERT INTO report_meta SELECT 1, strftime('%Y-%m-%dT%H:%M:%fZ','now'), COUNT(*) FROM job_part")
    conn.commit()
    return {table: conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0] for table in TABLES}


def digest(rows):
    return hashlib.sha256(json.dumps(sorted(rows), ensure_ascii=False).encode('utf-8')).hexdigest()


def oracle():
    """Independent arithmetic for the 20,000 jobs, accumulating integer cents."""
    sums = defaultdict(int)
    for n in range(1, 20001):
        done = date(2026, 1, 1) + timedelta(days=n % 90)
        if done < date(2026, 3, 1):
            continue
        key = (f'cnc-{n % 50 + 1:02d}', 'Bielefeld' if n % 50 == 0 else 'Gütersloh', f'tech-{n % 7}')
        sums[key] += sum((5 + k % 40) * 100 for k in range(1, 11))
    return sorted((*key, cents / 100) for key, cents in sums.items())
