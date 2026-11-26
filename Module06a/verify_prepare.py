"""Independently check every Task 1 history and CSV row against Module 5."""

import csv
from datetime import date, datetime, timedelta, timezone
import hashlib
from itertools import zip_longest
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from prepare import COLUMNS, HERE, prepare


def readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    checks = []

    def check(condition, message):
        if not condition:
            raise AssertionError(message)
        checks.append(message)

    source_path = HERE.parent / 'Module05' / 'normalize.db'
    source_digest = sha256(source_path)
    result = json.loads((HERE / 'prepare-results.json').read_text(encoding='utf-8'))
    check(result['prepare_sha256'] == sha256(HERE / 'prepare.py'),
          'Build evidence matches the current preparation script.')
    source, history = readonly(source_path), readonly(HERE / 'history.db')
    try:
        originals = source.execute('SELECT * FROM report_jobpart ORDER BY job_id, part_no').fetchall()
        check(len(originals) == 200_000, 'Module 5 supplies 200,000 original rows.')
        check(history.execute('PRAGMA quick_check').fetchall() == [('ok',)],
              'The history database passes SQLite quick_check.')
        source_dates = {date.fromisoformat(row[6]) for row in originals}
        shifted = {(day.isoformat(), copy): (day + timedelta(days=copy * 91)).isoformat()
                   for day in source_dates for copy in range(10)}
        expected_rows = (
            (row[0] + copy * 1_000_000, *row[1:6], shifted[row[6], copy])
            for copy in range(10) for row in originals
        )
        actual_rows = history.execute('SELECT * FROM report_history ORDER BY job_id, part_no')
        compared = 0
        for compared, (expected, actual) in enumerate(zip_longest(expected_rows, actual_rows), 1):
            if expected != actual:
                raise AssertionError(f'History row {compared} differs: {actual!r} != {expected!r}')
        check(compared == 2_000_000,
              'All 2,000,000 rows match Python date arithmetic and original field values, including multiplicity.')

        with (HERE / 'report_jobpart.csv').open(encoding='utf-8', newline='') as handle:
            reader = csv.reader(handle)
            check(tuple(next(reader)) == COLUMNS, 'The UTF-8 CSV has the required seven-column header.')
            csv_rows = 0
            expected_csv = ([str(value) for value in row] for row in originals)
            for csv_rows, (expected, actual) in enumerate(zip_longest(expected_csv, reader), 1):
                if expected != actual:
                    raise AssertionError(f'CSV row {csv_rows} differs from its original source row.')
        check(csv_rows == 200_000, 'All 200,000 CSV rows match the original source, including umlauts.')
        check(result['csv']['sha256'] == sha256(HERE / 'report_jobpart.csv'),
              'The recorded CSV checksum matches the exported file.')
        protected = [HERE / name for name in ('history.db', 'report_jobpart.csv', 'prepare-results.json')]
        before = {path.name: sha256(path) for path in protected}
        try:
            prepare(source_path, HERE)
        except FileExistsError:
            pass
        else:
            raise AssertionError('Existing outputs were overwritten.')
        check(before == {path.name: sha256(path) for path in protected},
              'A repeat run refuses existing outputs and preserves all three files.')

        variants = []
        for days in (91, 90):
            dates = {day + timedelta(days=copy * days) for copy in range(10) for day in source_dates}
            first, last = min(dates), max(dates)
            variants.append({'days_per_copy': days, 'rows': len(originals) * 10,
                             'min_date': first.isoformat(), 'max_date': last.isoformat(),
                             'distinct_dates': len(dates),
                             'missing_days_inside_range': (last - first).days + 1 - len(dates)})
        check(variants[0]['missing_days_inside_range'] == 9 and variants[1]['missing_days_inside_range'] == 0,
              '91-day shifts leave nine one-day gaps; 90-day shifts cover consecutive days.')
        month_examples = source.execute('''
            SELECT date('2026-01-31', '+1 month'), date('2026-01-31', '+91 days'),
                   date('2026-01-01', '+1 month'), date('2026-02-01', '+1 month')
        ''').fetchone()
    finally:
        source.close()
        history.close()

    # Exercise the 90-day option on a separate tiny database, keeping the full history intact.
    with TemporaryDirectory(prefix='module06a-check-') as folder:
        folder = Path(folder)
        fixture = folder / 'fixture.db'
        conn = sqlite3.connect(fixture)
        try:
            conn.execute('CREATE TABLE report_jobpart(job_id INTEGER, machine_id TEXT, site TEXT, '
                         'technician TEXT, part_no TEXT, part_price REAL, done_on TEXT)')
            conn.execute('INSERT INTO report_jobpart VALUES(1,?,?,?,?,?,?)',
                         ('cnc-01', 'Gütersloh', 'tech-1', 'P-0002', 7.0, '2026-01-31'))
            conn.commit()
        finally:
            conn.close()
        alternate = prepare(fixture, folder / 'ninety', days_per_copy=90)
        check(alternate['history']['rows'] == 10 and
              alternate['history']['max_date'] == (date(2026, 1, 31) + timedelta(days=9 * 90)).isoformat(),
              'The 90-day option creates the expected dates in a disposable fixture.')
    check(source_digest == sha256(source_path), 'Module 5 database bytes remain unchanged during verification.')
    output = {'run_utc': datetime.now(timezone.utc).isoformat(),
              'checks_passed': len(checks), 'checks': checks,
              'source_database_sha256': source_digest,
              'date_shift_experiments': variants,
              'sqlite_month_examples': {
                  '2026-01-31 plus 1 month': month_examples[0],
                  '2026-01-31 plus 91 days': month_examples[1],
                  '2026-01-01 plus 1 month': month_examples[2],
                  '2026-02-01 plus 1 month': month_examples[3]},
              'verification_script_sha256': sha256(Path(__file__))}
    (HERE / 'task1-checks.json').write_text(json.dumps(output, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'Task 1: {len(checks)} checks passed; 2,000,000 history rows and 200,000 CSV rows compared.')


if __name__ == '__main__':
    main()
