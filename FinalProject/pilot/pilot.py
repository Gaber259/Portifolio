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
QUALITY_COLUMNS = {
    **{name: columns for name, columns in COLUMNS.items() if name != "inspection"},
    "product_revision": ("revision_id", "product_name"),
    "test_spec": ("revision_id", "test_code", "unit", "lower_limit", "upper_limit"),
    "specimen": ("specimen_id", "revision_id", "phase", "part_id"),
    "test_measurement": ("specimen_id", "revision_id", "test_code", "measured_s", "value"),
}
TEXT_COLUMNS = {"shift_id", "source", "station", "reason", "revision_id", "product_name",
                "test_code", "unit", "specimen_id", "phase"}
REVISION = "housing-A"
REQUIREMENTS = {"width": ("um", 49900, 50100), "fit": ("um", 80, 160)}
STATION_REPORT = Path(__file__).with_name("station-report.sql").read_text(encoding="utf-8")


def shift_rows(seed):
    rng = random.Random(seed)
    fit_rng = random.Random(f"{seed}:fit")
    cutoff = 450 * 60
    shift_id = "pilot-01"
    stops = [(7200, 7560), (14400, 14880)]
    rows = {name: [] for name in QUALITY_COLUMNS}
    rows["product_revision"].append((REVISION, "Aluminium housing"))
    rows["test_spec"] = [(REVISION, code, *limits) for code, limits in REQUIREMENTS.items()]
    # Prototype measurements use seconds elapsed in their own test run.
    for specimen_id, width, fit in (("proto-01", 49900, 160), ("proto-02", 50020, 171),
                                    ("proto-03", 50010, None)):
        rows["specimen"].append((specimen_id, REVISION, "prototype", None))
        rows["test_measurement"].append((specimen_id, REVISION, "width", 20, width))
        if fit is not None:
            rows["test_measurement"].append((specimen_id, REVISION, "fit", 40, fit))
    rows["shift"].append((shift_id, cutoff, 600, seed, "synthetic"))
    rows["downtime"] = [(i, shift_id, "machining", start, end, "fixture adjustment")
                        for i, (start, end) in enumerate(stops, 1)]
    free_at = dict.fromkeys(STATIONS, 0)
    for part_id, released in enumerate(range(0, cutoff, 45), 1):
        rows["part"].append((part_id, shift_id, released))
        specimen_id = f"pilot-{part_id:04d}"
        rows["specimen"].append((specimen_id, REVISION, "pilot", part_id))
        durations = (rng.randint(23, 31), rng.randint(62, 78), rng.randint(30, 40),
                     rng.randint(20, 28), rng.randint(16, 24))
        width = 50000 + round(rng.gauss(0, 65))
        measurements = {"width": width, "fit": 120 + round(fit_rng.gauss(0, 22))}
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
                for code, value in measurements.items():
                    rows["test_measurement"].append((specimen_id, REVISION, code, finished, value))
                if any(not low <= measurements[code] <= high
                       for code, (_, low, high) in REQUIREMENTS.items()):
                    break
            arrived = finished
    return rows


def generate(directory, seed):
    rows = shift_rows(seed)
    directory.mkdir(parents=True, exist_ok=True)
    paths = {name: directory / f"{name}.csv" for name in QUALITY_COLUMNS}
    if any(path.exists() for path in paths.values()) or (directory / "inspection.csv").exists():
        raise ValueError("CSV files already exist. Choose a new data directory.")
    for name, columns in QUALITY_COLUMNS.items():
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
    quality_files = set(QUALITY_COLUMNS) - set(COLUMNS)
    has_quality = any((directory / f"{name}.csv").exists() for name in quality_files)
    if has_quality and (directory / "inspection.csv").exists():
        raise ValueError("Choose a data directory containing only one pilot format.")
    tables = QUALITY_COLUMNS if has_quality else COLUMNS
    records = {name: list(read_rows(directory, name, columns)) for name, columns in tables.items()}
    if len(records["shift"]) != 1 or not records["part"]:
        raise ValueError("Expected one shift with at least one part")
    database.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        if has_quality:
            schema += "\n" + Path(__file__).with_name("quality.sql").read_text(encoding="utf-8")
        with conn:
            conn.executescript("BEGIN IMMEDIATE;\n" + schema)
            existing = conn.execute("SELECT COUNT(*) FROM shift").fetchone()[0]
            if existing and has_quality != has_quality_records(conn):
                raise ValueError("This database uses a different pilot format. Choose a new file.")
            for name, columns in tables.items():
                fields = ", ".join(columns)
                if existing:
                    stored = conn.execute(f"SELECT {fields} FROM {name}").fetchall()
                    if sorted(stored, key=repr) != sorted(records[name], key=repr):
                        raise ValueError("This database contains a different pilot. Choose a new file.")
                else:
                    placeholders = ", ".join("?" for _ in columns)
                    conn.executemany(f"INSERT INTO {name} ({fields}) VALUES ({placeholders})", records[name])
            if has_quality:
                validate_quality(conn)
    print("Identical import verified. No rows added." if existing else f"Loaded pilot into {database}")


def has_quality_records(conn):
    table_exists = conn.execute(
        "SELECT 1 FROM sqlite_schema WHERE type = 'table' AND name = 'specimen'"
    ).fetchone()
    return bool(table_exists and conn.execute("SELECT 1 FROM specimen LIMIT 1").fetchone())


def validate_quality(conn):
    missing_specs = conn.execute("""
        SELECT revision_id FROM product_revision
        LEFT JOIN test_spec USING (revision_id)
        GROUP BY revision_id
        HAVING COUNT(DISTINCT CASE WHEN test_code IN ('width', 'fit') THEN test_code END) <> 2
    """).fetchone()
    missing_specimen = conn.execute("""
        SELECT p.part_id FROM part AS p LEFT JOIN specimen AS s USING (part_id)
        WHERE s.specimen_id IS NULL LIMIT 1
    """).fetchone()
    wrong_test_time = conn.execute("""
        SELECT s.part_id
        FROM test_measurement AS m JOIN specimen AS s USING (specimen_id)
        JOIN part AS p USING (part_id) JOIN shift AS h USING (shift_id)
        LEFT JOIN operation AS o ON o.part_id = p.part_id AND o.station = 'inspection'
        WHERE o.finished_s IS NULL OR m.measured_s < o.finished_s OR m.measured_s > h.duration_s
        LIMIT 1
    """).fetchone()
    if missing_specs or missing_specimen or wrong_test_time:
        raise ValueError("Expected width and fit specifications, one specimen per pilot part, "
                         "and pilot measurements within the shift after inspection finishes.")


def report(database, selected_shift=None):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        if selected_shift is None:
            shift = conn.execute("""
                SELECT shift_id, duration_s, target, seed FROM shift ORDER BY shift_id LIMIT 1
            """).fetchone()
        else:
            shift = conn.execute("""
                SELECT shift_id, duration_s, target, seed FROM shift WHERE shift_id = ?
            """, (selected_shift,)).fetchone()
        if shift is None:
            raise ValueError("Load a pilot shift first" if selected_shift is None
                             else f"No shift with ID {selected_shift}")
        shift_id, cutoff, target, seed = shift
        # Both subqueries expose one quality outcome per part at the shift cutoff.
        if has_quality_records(conn):
            quality_sql = """
                SELECT part_id, outcome FROM specimen_outcome WHERE phase = 'pilot'
            """
            quality_params = ()
        else:
            quality_sql = """
                SELECT part_id, result AS outcome FROM inspection WHERE measured_s <= ?
            """
            quality_params = (cutoff,)
        released, completed, failed, accepted = conn.execute(f"""
            SELECT COUNT(*), COUNT(packing.finished_s),
                   COUNT(CASE WHEN q.outcome = 'fail' THEN 1 END),
                   COUNT(CASE WHEN q.outcome = 'pass' AND packing.finished_s IS NOT NULL THEN 1 END)
            FROM part p
            LEFT JOIN ({quality_sql}) q ON p.part_id = q.part_id
            LEFT JOIN operation packing ON p.part_id = packing.part_id
                AND packing.station = 'packing' AND packing.finished_s <= ?
            WHERE p.shift_id = ? AND p.released_s < ?
        """, (*quality_params, cutoff, shift_id, cutoff)).fetchone()
        stations = conn.execute(STATION_REPORT, {"shift_id": shift_id}).fetchall()
    print(f"Synthetic shift {shift_id} | seed {seed} | {cutoff // 60} min")
    print(f"Released: {released} | Packed: {completed} | Rejected: {failed} | Unfinished: {released - accepted - failed}")
    print(f"Accepted: {accepted}/{target} | Target shortfall: {max(0, target - accepted)}")
    print(f"{'Station':<14}{'Finished':>10}{'Waiting':>10}{'In process':>13}{'Avg wait (min)':>16}"
          f"{'Downtime (min)':>17}")
    by_station = {row[0]: row[1:] for row in stations}
    for station in STATIONS:
        finished, waiting, active, wait_s, downtime_s = by_station.get(station, (0, 0, 0, 0, 0))
        print(f"{station:<14}{finished:>10}{waiting:>10}{active:>13}{wait_s / 60:>16.2f}"
              f"{downtime_s / 60:>17.2f}")


def trace(database, specimen_id):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        if not has_quality_records(conn):
            raise ValueError("Generate and load a pilot with product testing to use trace.")
        specimen = conn.execute("""
            SELECT revision_id, phase, part_id, outcome
            FROM specimen_outcome WHERE specimen_id = ?
        """, (specimen_id,)).fetchone()
        if specimen is None:
            raise ValueError(f"No specimen with ID {specimen_id}")
        revision, phase, part_id, outcome = specimen
        tests = conn.execute("""
            SELECT test_code, value, unit, lower_limit, upper_limit, outcome
            FROM test_outcome WHERE specimen_id = ? ORDER BY test_code
        """, (specimen_id,)).fetchall()
        operations = conn.execute("""
            SELECT station, arrived_s, started_s, finished_s
            FROM operation WHERE part_id = ? ORDER BY arrived_s
        """, (part_id,)).fetchall()
    print(f"{specimen_id} | {revision} | {phase} | quality: {outcome}")
    for code, value, unit, low, high, status in tests:
        reading = "awaiting measurement" if value is None else f"{value} {unit}"
        print(f"  {code}: {reading} | limits {low} to {high} {unit} | {status}")
    for station, arrived, started, finished in operations:
        if finished is not None:
            status = f"started {started}s, finished {finished}s"
        elif started is not None:
            status = f"started {started}s, in process at shift end"
        else:
            status = "waiting at shift end"
        print(f"  {station}: arrived {arrived}s, {status}")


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
    query.add_argument("--shift", help="Shift ID to report")
    detail = commands.add_parser("trace")
    detail.add_argument("database", type=Path)
    detail.add_argument("specimen_id")
    args = parser.parse_args()
    try:
        if args.command == "generate":
            generate(args.directory, args.seed)
        elif args.command == "load":
            load(args.directory, args.database)
        elif args.command == "report":
            report(args.database, args.shift)
        else:
            trace(args.database, args.specimen_id)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
