"""Core Task 7: create ZSTD Parquet and verify every field against SQLite."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import platform
from time import perf_counter
import duckdb
from to_parquet import HERE, sha256, compare_rows, SUMMARY, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=HERE)
    args = parser.parse_args()
    dest = args.output_dir.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    out, evidence = dest/'report_zstd.parquet', dest/'compression-results.json'
    if out.exists() or evidence.exists():
        parser.error('Output exists; use a new --output-dir for another run.')
    source, database = HERE/'report_history.parquet', HERE/'history.db'
    prior = json.loads((HERE/'parquet-results.json').read_text(encoding='utf-8'))
    before = {p.name: sha256(p) for p in (source, database)}
    if before[source.name] != prior['parquet']['file_sha256'] or before[database.name] != prior['sqlite_history']['file_sha256']:
        raise ValueError('Inputs differ from Task 2.')
    con = duckdb.connect(config={'threads': 1})
    sq = sqlite3.connect(database.as_uri()+'?mode=ro', uri=True)
    try:
        start = perf_counter()
        con.execute("COPY (SELECT * FROM read_parquet(?)) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)", [str(source), str(out)])
        write_ms = (perf_counter()-start)*1000
        content = compare_rows(sq, con, out)
        if content['ordered_rows_sha256'] != prior['content_comparison']['ordered_rows_sha256']:
            raise ValueError('Content digest differs from Task 2.')
        totals = summary(con.execute(SUMMARY+'read_parquet(?)', [str(out)]).fetchone())
        codecs = [r[0] for r in con.execute('SELECT DISTINCT compression FROM parquet_metadata(?)', [str(out)]).fetchall()]
        if codecs != ['ZSTD']:
            raise ValueError('Unexpected compression codec')
    finally:
        sq.close()
        con.close()
    if before != {p.name: sha256(p) for p in (source, database)}:
        raise ValueError('Input changed')
    result = {'run_utc': datetime.now(timezone.utc).isoformat(), 'python': platform.python_version(),
              'duckdb': duckdb.__version__, 'threads': 1, 'source_bytes': source.stat().st_size,
              'zstd_bytes': out.stat().st_size, 'reduction_percent': (1-out.stat().st_size/source.stat().st_size)*100,
              'compression': codecs, 'conversion_ms_single_run': write_ms,
              'totals': totals, 'content_comparison': content, 'input_sha256': before,
              'output_sha256': sha256(out), 'inputs_unchanged': True,
              'scope': 'Compression and full-content verification only; no query-speed or crash-recovery claim.'}
    evidence.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
