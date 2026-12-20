"""Compare plans and timings for the pilot's station report."""

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from pilot import STATION_REPORT, shift_rows

SHIFT_COUNT = 64
RUNS = 9
QUERIES_PER_RUN = 24
INDEX = "CREATE INDEX ix_part_shift ON part(shift_id)"


def build_history(database):
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    with closing(sqlite3.connect(database)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(schema)
        next_part = next_stop = 0
        with conn:
            for slot in range(SHIFT_COUNT):
                rows = shift_rows(42 + slot)
                shift_id = f"bench-{slot:02d}"
                _, duration, target, seed, source = rows["shift"][0]
                conn.execute("INSERT INTO shift VALUES (?, ?, ?, ?, ?)",
                             (shift_id, duration, target, seed, source))
                conn.executemany("INSERT INTO part VALUES (?, ?, ?)", (
                    (part_id + next_part, shift_id, released)
                    for part_id, _, released in rows["part"]
                ))
                conn.executemany("INSERT INTO operation VALUES (?, ?, ?, ?, ?)", (
                    (part_id + next_part, *operation)
                    for part_id, *operation in rows["operation"]
                ))
                conn.executemany("INSERT INTO downtime VALUES (?, ?, ?, ?, ?, ?)", (
                    (stop_id + next_stop, shift_id, *stop)
                    for stop_id, _, *stop in rows["downtime"]
                ))
                next_part += len(rows["part"])
                next_stop += len(rows["downtime"])
        conn.execute("ANALYZE")
        conn.commit()
        return conn.execute("SELECT COUNT(*) FROM operation").fetchone()[0]


def timed(connection, params, expected):
    start = perf_counter_ns()
    actual = [connection.execute(STATION_REPORT, item).fetchall() for item in params]
    elapsed_ms = (perf_counter_ns() - start) / 1_000_000 / len(params)
    if actual != expected:
        raise ValueError("Station report returned different results")
    return elapsed_ms


def benchmark():
    # Spread the selected shifts across the history, using the same order in both runs.
    params = [{"shift_id": f"bench-{i * 13 % SHIFT_COUNT:02d}"} for i in range(QUERIES_PER_RUN)]
    with TemporaryDirectory(prefix="rheinwerk-index-") as directory:
        base_file = Path(directory) / "baseline.db"
        indexed_file = Path(directory) / "indexed.db"
        operations = build_history(base_file)
        print(f"SQLite {sqlite3.sqlite_version} | {SHIFT_COUNT} shifts | {operations:,} operations")
        print(f"{RUNS} alternating runs, {QUERIES_PER_RUN} shift queries per run. Times per query.")
        with closing(sqlite3.connect(base_file)) as baseline, closing(sqlite3.connect(indexed_file)) as indexed:
            baseline.backup(indexed)
            indexed.execute(INDEX)
            indexed.execute("ANALYZE")
            indexed.commit()
            print(f"Candidate: {INDEX}")
            print(f"Database files: {base_file.stat().st_size:,} bytes baseline, "
                  f"{indexed_file.stat().st_size:,} bytes indexed")
            candidates = {"baseline": baseline, "indexed": indexed}
            expected = [baseline.execute(STATION_REPORT, item).fetchall() for item in params]
            for name, connection in candidates.items():
                print(f"\n{name} plan:")
                for *_, detail in connection.execute("EXPLAIN QUERY PLAN " + STATION_REPORT, params[0]):
                    print(f"  {detail}")
                timed(connection, params, expected)
            times = {name: [] for name in candidates}
            for i in range(RUNS):
                order = ("baseline", "indexed") if i % 2 == 0 else ("indexed", "baseline")
                for name in order:
                    times[name].append(timed(candidates[name], params, expected))
        for name, samples in times.items():
            print(f"\n{name}: median {median(samples):.3f} ms "
                  f"[{min(samples):.3f}–{max(samples):.3f}]")
            print("  Samples: " + ", ".join(f"{sample:.3f}" for sample in samples) + " ms")
        print(f"Matched every result across {RUNS * QUERIES_PER_RUN:,} indexed and baseline query pairs.")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    benchmark()
