"""Measure the isolated alarm-trigger cost for 10,000 inserted readings.

Each sample uses a fresh disposable on-disk database and one committed batch.
Run: python -X utf8 Module04/bench.py
"""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import platform
import sqlite3
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from ingest import HERE, create_schema

INSERT = 'INSERT INTO reading(sensor_id,ts,value,interval_s) VALUES(?,?,?,?)'


def measure(path, rows, *, alarm):
    conn = sqlite3.connect(path)
    try:
        conn.execute('PRAGMA journal_mode=DELETE')
        conn.execute('PRAGMA synchronous=FULL')
        create_schema(conn)
        # Same tables, unique index, and view in both cases. Only the alarm differs.
        conn.execute('DROP TRIGGER trg_reading_audit')
        if not alarm:
            conn.execute('DROP TRIGGER trg_vib_alarm')
        settings = {name: conn.execute('PRAGMA ' + name).fetchone()[0]
                    for name in ['foreign_keys', 'journal_mode', 'synchronous', 'page_size']}
        assert settings['foreign_keys'] == 1
        start = perf_counter_ns()
        with conn:
            conn.executemany(INSERT, rows)
        elapsed_ms = (perf_counter_ns() - start) / 1_000_000
        count = conn.execute('SELECT COUNT(*) FROM reading').fetchone()[0]
        alarms = conn.execute('SELECT COUNT(*) FROM alarm').fetchone()[0]
        assert count == 10000 and alarms == (5000 if alarm else 0)
        # Ordered full result digest also detects changed readings between conditions.
        actual = conn.execute('SELECT sensor_id,ts,value,interval_s FROM reading ORDER BY ts').fetchall()
        assert actual == rows
        return {'milliseconds': elapsed_ms, 'readings': count, 'alarms': alarms,
                'database_bytes': path.stat().st_size, 'settings': settings}
    finally:
        conn.close()


def main():
    origin = datetime(2026, 3, 1)
    rows = [(2, (origin + timedelta(seconds=i)).strftime('%Y-%m-%d %H:%M:%S'),
             2.7 if i % 2 == 0 else 1.2, 1) for i in range(10000)]
    samples = {'without_alarm': [], 'with_alarm': []}
    run_order = []
    with TemporaryDirectory(prefix='module04-bench-') as folder:
        folder = Path(folder)
        for enabled in (False, True):
            measure(folder / f'warmup-{enabled}.db', rows, alarm=enabled)
        for trial in range(5):
            order = (False, True) if trial % 2 == 0 else (True, False)
            for enabled in order:
                name = 'with_alarm' if enabled else 'without_alarm'
                samples[name].append(measure(folder / f'{trial}-{name}.db', rows, alarm=enabled))
                run_order.append(name)
    medians = {name: median(row['milliseconds'] for row in values) for name, values in samples.items()}
    ratio = medians['with_alarm'] / medians['without_alarm']
    result = {'run_utc': datetime.now(timezone.utc).isoformat(), 'python': platform.python_version(),
              'sqlite': sqlite3.sqlite_version, 'platform': platform.platform(),
              'rows_per_batch': 10000, 'high_vibration_fraction': 0.5,
              'warmups_per_condition': 1, 'samples_per_condition': 5,
              'run_order': run_order, 'samples': samples, 'median_ms': medians,
              'with_without_ratio': ratio,
              'input_sha256': hashlib.sha256(json.dumps(rows).encode()).hexdigest()}
    (HERE / 'trigger-cost.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    lines = ['# Alarm-trigger cost — measured results', '',
             f"Run (UTC): {result['run_utc']}. Python {result['python']}; SQLite {result['sqlite']}.", '',
             'Each sample inserts 10,000 identical input readings into a fresh on-disk database.',
             'Half the readings exceed 2.0 mm/s, so the enabled trigger must insert 5,000 alarms.',
             'Schema, unique index, foreign-key settings, and input are identical between conditions.',
             'The audit trigger is absent in both cases to isolate the INSERT alarm trigger.', '',
             'One warm-up per condition is excluded. Five samples are measured per condition,',
             'alternating the order of each pair. Timing covers executemany and the transaction commit;',
             'setup, connection opening, data generation, and verification are outside the timer.',
             'Journal mode is DELETE and synchronous is FULL. Temporary database files are removed after closing.', '',
             '| Condition | Median ms / 10,000 | Median microseconds / reading | Reading rows | Alarm rows |',
             '| --- | ---: | ---: | ---: | ---: |']
    for name, value in medians.items():
        lines.append(f"| {name} | {value:.3f} | {value / 10:.3f} | 10,000 | {5000 if name == 'with_alarm' else 0:,} |")
    lines += ['', f'Observed with/without time ratio: **{ratio:.3f}x**; measured change: **{(ratio - 1) * 100:+.1f}%**.', '',
              'The enabled case includes the metric lookup, condition evaluation, and writing alarm rows.',
              'It is not a measurement of trigger dispatch alone. The overhead depends on how many alarms fire,',
              'transaction size, storage, and machine load; these timings are not a universal cost estimate.', '',
              '## Every measured sample (milliseconds)', '']
    for name, values in samples.items():
        lines.append(f"- {name}: " + ', '.join(f"{row['milliseconds']:.3f}" for row in values))
    lines += ['', 'All samples verified 10,000 unchanged readings and the expected alarm count.',
              '[Raw samples and environment](trigger-cost.json) · [Benchmark script](bench.py)', '']
    (HERE / 'trigger-cost.md').write_text('\n'.join(lines), encoding='utf-8')
    print('PASS: all 12 batches (2 warm-ups + 10 measured) preserve 10,000 readings and expected alarm counts')
    print(f'Alarm-trigger time ratio: {ratio:.3f}x; medians: {medians}')


if __name__ == '__main__':
    main()
