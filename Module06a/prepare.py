"""Task 1: expand Module 5's report and export its original rows as UTF-8 CSV."""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import sys


HERE = Path(__file__).resolve().parent
COPIES = 10
JOB_OFFSET = 1_000_000
COLUMNS = ('job_id', 'machine_id', 'site', 'technician',
           'part_no', 'part_price', 'done_on')


def prepare(source, output_dir, days_per_copy=91):
    source, output_dir = Path(source).resolve(), Path(output_dir).resolve()
    if not source.is_file():
        raise FileNotFoundError(f'Module 5 database is missing: {source}')
    if days_per_copy < 1:
        raise ValueError('The date shift must be a positive number of days.')
    output_dir.mkdir(parents=True, exist_ok=True)
    database = output_dir / 'history.db'
    csv_path = output_dir / 'report_jobpart.csv'
    evidence = output_dir / 'prepare-results.json'
    for path in (database, csv_path, evidence):
        if path.exists():
            raise FileExistsError(f'Output already exists; choose another --output-dir: {path}')

    # A read-only attachment prevents this script from changing Module 5.
    conn = sqlite3.connect(database.as_uri() + '?mode=rwc', uri=True)
    try:
        conn.execute('ATTACH DATABASE ? AS m5', (source.as_uri() + '?mode=ro',))
        conn.execute('BEGIN')
        actual_columns = tuple(row[1] for row in conn.execute('PRAGMA m5.table_info(report_jobpart)'))
        if actual_columns != COLUMNS:
            raise ValueError(f'Unexpected source columns: {actual_columns}')
        source_rows, source_first, source_last, source_cents = conn.execute('''
            SELECT COUNT(*), MIN(done_on), MAX(done_on),
                   SUM(CAST(ROUND(part_price * 100) AS INTEGER))
            FROM m5.report_jobpart
        ''').fetchone()
        if not source_rows:
            raise ValueError('The Module 5 report is empty.')
        invalid = conn.execute('''
            SELECT COUNT(*) FROM m5.report_jobpart
            WHERE job_id IS NULL OR typeof(job_id) <> 'integer'
               OR job_id < 1 OR job_id >= ?
               OR machine_id IS NULL OR site IS NULL OR technician IS NULL
               OR part_no IS NULL OR part_price IS NULL
               OR typeof(part_price) NOT IN ('integer', 'real') OR part_price < 0
               OR done_on IS NULL OR date(done_on) IS NULL OR date(done_on) <> done_on
        ''', (JOB_OFFSET,)).fetchone()[0]
        duplicates = conn.execute('''
            SELECT COUNT(*) FROM (
                SELECT job_id, part_no FROM m5.report_jobpart
                GROUP BY job_id, part_no HAVING COUNT(*) > 1
            )
        ''').fetchone()[0]
        if invalid or duplicates:
            raise ValueError(f'Source has {invalid} invalid rows and {duplicates} duplicate job/part keys.')

        conn.execute('''CREATE TABLE report_history(
            job_id INTEGER, machine_id TEXT, site TEXT, technician TEXT,
            part_no TEXT, part_price REAL, done_on TEXT
        )''')
        conn.execute('''
            WITH RECURSIVE copies(k) AS (
                SELECT 0 UNION ALL SELECT k + 1 FROM copies WHERE k < ?
            )
            INSERT INTO report_history
            SELECT r.job_id + k * ?, r.machine_id, r.site, r.technician,
                   r.part_no, r.part_price,
                   date(r.done_on, '+' || (k * ?) || ' days')
            FROM m5.report_jobpart AS r CROSS JOIN copies
        ''', (COPIES - 1, JOB_OFFSET, days_per_copy))
        history_rows, history_first, history_last, history_cents = conn.execute('''
            SELECT COUNT(*), MIN(done_on), MAX(done_on),
                   SUM(CAST(ROUND(part_price * 100) AS INTEGER))
            FROM report_history
        ''').fetchone()
        if history_rows != source_rows * COPIES or history_cents != source_cents * COPIES:
            raise ValueError('Expanded row count or price total does not match ten source copies.')

        # Task 2 expands this ORIGINAL 200k-row CSV independently in DuckDB.
        # Exporting the 2M-row history here would expand it again to 20M rows.
        source_digest = hashlib.sha256()
        with csv_path.open('x', encoding='utf-8', newline='') as handle:
            writer = csv.writer(handle)
            writer.writerow(COLUMNS)
            cursor = conn.execute('SELECT * FROM m5.report_jobpart ORDER BY job_id, part_no')
            for row in cursor:
                writer.writerow(row)
                source_digest.update((json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8'))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    result = {
        'run_utc': datetime.now(timezone.utc).isoformat(),
        'python': sys.version.split()[0],
        'sqlite': sqlite3.sqlite_version,
        'copies': COPIES,
        'days_per_copy': days_per_copy,
        'job_id_offset': JOB_OFFSET,
        'source': {'table': 'report_jobpart', 'rows': source_rows,
                   'min_date': source_first, 'max_date': source_last,
                   'price_total_cents': source_cents,
                   'ordered_rows_sha256': source_digest.hexdigest()},
        'history': {'table': 'report_history', 'rows': history_rows,
                    'min_date': history_first, 'max_date': history_last,
                    'price_total_cents': history_cents,
                    'bytes': database.stat().st_size},
        'csv': {'rows': source_rows, 'encoding': 'utf-8',
                'bytes': csv_path.stat().st_size,
                'sha256': hashlib.sha256(csv_path.read_bytes()).hexdigest()},
        'prepare_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    with evidence.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, indent=2, ensure_ascii=False)
        handle.write('\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=HERE.parent / 'Module05' / 'normalize.db')
    parser.add_argument('--output-dir', type=Path, default=HERE)
    parser.add_argument('--days-per-copy', type=int, default=91)
    args = parser.parse_args()
    try:
        result = prepare(args.source, args.output_dir, args.days_per_copy)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f'{exc}\n')
    print(f"source rows : {result['source']['rows']:,}")
    print(f"history rows: {result['history']['rows']:,}")
    print(f"history dates: {result['history']['min_date']} to {result['history']['max_date']}")
    print(f"csv rows    : {result['csv']['rows']:,}")
    print(f"csv bytes   : {result['csv']['bytes']:,} (UTF-8)")


if __name__ == '__main__':
    main()
