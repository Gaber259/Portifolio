"""Task 2: expand the original CSV into Parquet and compare it with SQLite."""

import argparse
from datetime import datetime, timezone
import hashlib
from itertools import zip_longest
import json
from pathlib import Path
import sqlite3
import sys

import duckdb


HERE = Path(__file__).resolve().parent
COLUMNS = 'job_id, machine_id, site, technician, part_no, part_price, done_on'
SUMMARY = '''SELECT COUNT(*), MIN(done_on), MAX(done_on),
                   ROUND(SUM(part_price), 2),
                   SUM(CAST(ROUND(part_price * 100) AS BIGINT)) FROM '''


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def summary(row):
    return {'rows': row[0], 'min_date': str(row[1]), 'max_date': str(row[2]),
            'price_total': row[3], 'price_total_cents': row[4]}


def batches(cursor):
    while rows := cursor.fetchmany(8192):
        yield from rows


def compare_rows(sqlite_conn, duck_conn, parquet):
    """Compare complete sorted rows; the conversion formula is not reused here."""
    sqlite_rows = sqlite_conn.execute(
        f'SELECT {COLUMNS} FROM report_history ORDER BY job_id, part_no')
    duck_rows = duck_conn.execute('''
        SELECT job_id, machine_id, site, technician, part_no, part_price,
               CAST(done_on AS VARCHAR) AS done_on
        FROM read_parquet(?) ORDER BY job_id, part_no
    ''', [str(parquet)])
    digest = hashlib.sha256()
    count = 0
    for count, (left, right) in enumerate(zip_longest(batches(sqlite_rows), batches(duck_rows)), 1):
        if left != right:
            raise ValueError(f'SQLite and Parquet differ at sorted row {count}.')
        digest.update((json.dumps(left, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8'))
    return {'rows_compared': count, 'ordered_rows_sha256': digest.hexdigest(),
            'method': 'All seven fields, ordered by job_id and part_no; ISO dates, UTF-8 JSON arrays, LF separators.'}


def convert(input_dir, output_dir):
    input_dir, output_dir = Path(input_dir).resolve(), Path(output_dir).resolve()
    csv_path = input_dir / 'report_jobpart.csv'
    database = input_dir / 'history.db'
    preparation = input_dir / 'prepare-results.json'
    for path in (csv_path, database, preparation):
        if not path.is_file():
            raise FileNotFoundError(f'Task 1 input is missing: {path}')
    parquet = output_dir / 'report_history.parquet'
    evidence = output_dir / 'parquet-results.json'
    for path in (parquet, evidence):
        if path.exists():
            raise FileExistsError(f'Output already exists; choose another --output-dir: {path}')
    record = json.loads(preparation.read_text(encoding='utf-8'))
    csv_digest = sha256(csv_path)
    if csv_digest != record['csv']['sha256']:
        raise ValueError('The CSV has changed since Task 1; rebuild and verify the inputs first.')
    copies, days, offset = record['copies'], record['days_per_copy'], record['job_id_offset']
    if any(type(value) is not int or value < 1 for value in (copies, days, offset)):
        raise ValueError('Task 1 expansion settings must be positive integers.')
    database_digest = sha256(database)
    output_dir.mkdir(parents=True, exist_ok=True)
    sq = sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)
    con = duckdb.connect()
    try:
        # Read the complete CSV with explicit types, including a calendar DATE.
        con.execute('''
            CREATE TEMP TABLE source_rows AS
            SELECT * FROM read_csv(?, header = true, encoding = 'utf-8',
                columns = {'job_id':'BIGINT', 'machine_id':'VARCHAR', 'site':'VARCHAR',
                           'technician':'VARCHAR', 'part_no':'VARCHAR',
                           'part_price':'DOUBLE', 'done_on':'DATE'})
        ''', [str(csv_path)])
        csv_summary = summary(con.execute(SUMMARY + 'source_rows').fetchone())
        if any(csv_summary[key] != record['source'][key]
               for key in ('rows', 'min_date', 'max_date', 'price_total_cents')):
            raise ValueError('Typed CSV contents do not match the Task 1 source totals.')

        # The source is 200k rows. DuckDB applies the same ten-copy transformation.
        con.execute('''
            COPY (
                SELECT r.job_id + k * ? AS job_id, r.machine_id, r.site,
                       r.technician, r.part_no, r.part_price,
                       r.done_on + CAST(k * ? AS INTEGER) AS done_on
                FROM source_rows AS r CROSS JOIN range(0, ?) AS copies(k)
            ) TO ? (FORMAT PARQUET, COMPRESSION SNAPPY)
        ''', [offset, days, copies, str(parquet)])
        sqlite_summary = summary(sq.execute(SUMMARY + 'report_history').fetchone())
        parquet_summary = summary(con.execute(SUMMARY + 'read_parquet(?)', [str(parquet)]).fetchone())
        if sqlite_summary != parquet_summary:
            raise ValueError(f'Summary mismatch: SQLite {sqlite_summary}; Parquet {parquet_summary}')
        if any(sqlite_summary[key] != record['history'][key]
               for key in ('rows', 'min_date', 'max_date', 'price_total_cents')):
            raise ValueError('The SQLite history no longer matches Task 1 evidence.')
        contents = compare_rows(sq, con, parquet)
        schema = [{'column': row[0], 'type': row[1]} for row in con.execute(
            'DESCRIBE SELECT * FROM read_parquet(?)', [str(parquet)]).fetchall()]
        compression = [row[0] for row in con.execute(
            'SELECT DISTINCT compression FROM parquet_metadata(?) ORDER BY compression', [str(parquet)]).fetchall()]
        row_groups = con.execute(
            'SELECT COUNT(DISTINCT row_group_id) FROM parquet_metadata(?)', [str(parquet)]).fetchone()[0]
        threads = con.execute("SELECT current_setting('threads')").fetchone()[0]
    finally:
        sq.close()
        con.close()
    if database_digest != sha256(database) or csv_digest != sha256(csv_path):
        raise ValueError('Task 1 input files changed during conversion.')

    result = {'run_utc': datetime.now(timezone.utc).isoformat(),
              'python': sys.version.split()[0], 'sqlite': sqlite3.sqlite_version,
              'duckdb': duckdb.__version__, 'duckdb_threads': threads,
              'copies': copies, 'days_per_copy': days, 'job_id_offset': offset,
              'csv_source': {**csv_summary, 'sha256': csv_digest},
              'sqlite_history': {**sqlite_summary, 'bytes': database.stat().st_size,
                                 'file_sha256': database_digest},
              'parquet': {**parquet_summary, 'bytes': parquet.stat().st_size,
                          'file_sha256': sha256(parquet), 'schema': schema,
                          'compression': compression, 'row_groups': row_groups},
              'content_comparison': contents,
              'sqlite_to_parquet_size_ratio': database.stat().st_size / parquet.stat().st_size,
              'inputs_unchanged': True, 'conversion_script_sha256': sha256(__file__)}
    with evidence.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    print(f"sqlite rows : {sqlite_summary['rows']:,}")
    print(f"parquet rows: {parquet_summary['rows']:,}")
    print(f"price total : {parquet_summary['price_total']:,.2f} in both datasets")
    print(f"rows compared: {contents['rows_compared']:,} (all seven columns match)")
    print(f"sqlite bytes: {database.stat().st_size:,}")
    print(f"parquet bytes: {parquet.stat().st_size:,} (Snappy)")
    print(f"size ratio  : {result['sqlite_to_parquet_size_ratio']:.2f}x")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, default=HERE)
    parser.add_argument('--output-dir', type=Path, default=HERE)
    args = parser.parse_args()
    try:
        convert(args.input_dir, args.output_dir)
    except (OSError, ValueError, KeyError, sqlite3.Error, duckdb.Error) as exc:
        parser.exit(1, f'{exc}\n')


if __name__ == '__main__':
    main()
