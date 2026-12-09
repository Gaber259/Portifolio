"""Generate, load, and report one synthetic production shift."""

import argparse
import csv
import random
import sqlite3
from contextlib import closing
from pathlib import Path

STATIONS = ("preparation", "machining", "assembly", "inspection", "packing")
COLUMNS = {
    "shift": ("shift_id", "duration_s", "target", "seed", "source"),
    "part": ("part_id", "shift_id", "released_s"),
    "operation": ("part_id", "station", "arrived_s", "started_s", "finished_s"),
    "downtime": ("stop_id", "shift_id", "station", "starts_s", "ends_s", "reason"),
    "inspection": ("part_id", "measured_s", "width_um"),
}
TEXT_COLUMNS = {"shift_id", "source", "station", "reason"}


def shift_rows(seed):
    rng = random.Random(seed)
    cutoff = 450 * 60
    shift_id = "pilot-01"
    stops = [(7200, 7560), (14400, 14880)]
    rows = {name: [] for name in COLUMNS}
    rows["shift"].append((shift_id, cutoff, 600, seed, "synthetic"))
    rows["downtime"] = [(i, shift_id, "machining", start, end, "fixture adjustment")
                        for i, (start, end) in enumerate(stops, 1)]
    free_at = dict.fromkeys(STATIONS, 0)
    for part_id, released in enumerate(range(0, cutoff, 45), 1):
        rows["part"].append((part_id, shift_id, released))
        durations = (rng.randint(23, 31), rng.randint(62, 78), rng.randint(30, 40),
                     rng.randint(20, 28), rng.randint(16, 24))
        width = 50000 + round(rng.gauss(0, 65))
        arrived = released
        for station, duration in zip(STATIONS, durations, strict=True):
            started = max(arrived, free_at[station])
            finished = started + duration
            if station == "machining":
                for stop_start, stop_end in stops:
                    if stop_start <= started < stop_end:
                        started = stop_end
                        finished = started + duration
                    elif started < stop_start < finished:
                        finished += stop_end - stop_start
            if arrived >= cutoff:
                break
            started_in_shift = started if started < cutoff else None
            finished_in_shift = finished if finished <= cutoff else None
            rows["operation"].append((part_id, station, arrived, started_in_shift, finished_in_shift))
            free_at[station] = finished
            if finished_in_shift is None:
                break
            if station == "inspection":
                rows["inspection"].append((part_id, finished, width))
                if not 49900 <= width <= 50100:
                    break
            arrived = finished
    return rows


def generate(directory, seed):
    rows = shift_rows(seed)
    directory.mkdir(parents=True, exist_ok=True)
    paths = {name: directory / f"{name}.csv" for name in COLUMNS}
    if any(path.exists() for path in paths.values()):
        raise ValueError("CSV files already exist. Choose a new data directory.")
    for name, columns in COLUMNS.items():
        with paths[name].open("x", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(columns)
            writer.writerows(rows[name])
    print(f"Generated {len(rows['part'])} synthetic parts using seed {seed} in {directory}")


def read_rows(directory, name, columns):
    with (directory / f"{name}.csv").open(encoding="utf-8", newline="") as file:
        reader = csv.reader(file)
        if next(reader, None) != list(columns):
            raise ValueError(f"{name}.csv has an unexpected header")
        for line, row in enumerate(reader, 2):
            if len(row) != len(columns):
                raise ValueError(f"{name}.csv line {line} has an unexpected column count")
            yield tuple(value if column in TEXT_COLUMNS else int(value) if value else None
                        for column, value in zip(columns, row, strict=True))


def load(directory, database):
    records = {name: list(read_rows(directory, name, columns)) for name, columns in COLUMNS.items()}
    if len(records["shift"]) != 1 or not records["part"]:
        raise ValueError("Expected one shift with at least one part")
    database.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute("SELECT COUNT(*) FROM shift").fetchone()[0]
            for name, columns in COLUMNS.items():
                fields = ", ".join(columns)
                if existing:
                    stored = conn.execute(f"SELECT {fields} FROM {name}").fetchall()
                    if sorted(stored, key=repr) != sorted(records[name], key=repr):
                        raise ValueError("This database contains a different pilot. Choose a new file.")
                else:
                    placeholders = ", ".join("?" for _ in columns)
                    conn.executemany(f"INSERT INTO {name} ({fields}) VALUES ({placeholders})", records[name])
    print("Identical import verified. No rows added." if existing else f"Loaded pilot into {database}")


def report(database):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        shift = conn.execute("SELECT shift_id, duration_s, target, seed FROM shift").fetchone()
        if shift is None:
            raise ValueError("Load a pilot shift first")
        shift_id, cutoff, target, seed = shift
        released, completed, failed, accepted = conn.execute("""
            SELECT COUNT(*), COUNT(packing.finished_s),
                   COUNT(CASE WHEN i.result = 'fail' THEN 1 END),
                   COUNT(CASE WHEN i.result = 'pass' AND packing.finished_s IS NOT NULL THEN 1 END)
            FROM part p
            LEFT JOIN inspection i ON p.part_id = i.part_id AND i.measured_s <= ?
            LEFT JOIN operation packing ON p.part_id = packing.part_id
                AND packing.station = 'packing' AND packing.finished_s <= ?
            WHERE p.shift_id = ? AND p.released_s < ?
        """, (cutoff, cutoff, shift_id, cutoff)).fetchone()
        stations = conn.execute("""
            SELECT station, COUNT(finished_s),
                   SUM(CASE WHEN started_s IS NULL THEN 1 ELSE 0 END),
                   SUM(CASE WHEN started_s IS NOT NULL AND finished_s IS NULL THEN 1 ELSE 0 END),
                   AVG(COALESCE(started_s, ?) - arrived_s)
            FROM operation JOIN part USING (part_id)
            WHERE part.shift_id = ?
            GROUP BY station
        """, (cutoff, shift_id)).fetchall()
        stop_time = conn.execute("SELECT SUM(ends_s - starts_s) FROM downtime WHERE shift_id = ?",
                                 (shift_id,)).fetchone()[0] or 0
    print(f"Synthetic shift {shift_id} | seed {seed} | {cutoff // 60} min")
    print(f"Released: {released} | Packed: {completed} | Rejected: {failed} | Unfinished: {released - completed - failed}")
    print(f"Accepted: {accepted}/{target} | Target shortfall: {max(0, target - accepted)}")
    print(f"Recorded machining downtime: {stop_time / 60:.1f} min")
    print(f"{'Station':<14}{'Finished':>10}{'Waiting':>10}{'In process':>13}{'Avg wait (min)':>16}")
    by_station = {row[0]: row[1:] for row in stations}
    for station in STATIONS:
        finished, waiting, active, wait_s = by_station.get(station, (0, 0, 0, 0))
        print(f"{station:<14}{finished:>10}{waiting:>10}{active:>13}{wait_s / 60:>16.2f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    gen = commands.add_parser("generate")
    gen.add_argument("directory", type=Path)
    gen.add_argument("--seed", type=int, default=42)
    ingest = commands.add_parser("load")
    ingest.add_argument("directory", type=Path)
    ingest.add_argument("database", type=Path)
    query = commands.add_parser("report")
    query.add_argument("database", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "generate":
            generate(args.directory, args.seed)
        elif args.command == "load":
            load(args.directory, args.database)
        else:
            report(args.database)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
