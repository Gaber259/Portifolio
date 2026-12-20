"""Demonstrate the pilot's replay, rollback, and action history in a temporary directory."""

import csv
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from actions import create_action, set_status, show_history
from pilot import generate, load


def expect_rejection(operation, reason):
    try:
        operation()
    except sqlite3.IntegrityError as exc:
        if reason not in str(exc):
            raise
        print(f"Rejected as expected: {exc}")
    else:
        raise ValueError(f"Expected SQLite to reject: {reason}")


def invalid_import(source, root, label, column, value, reason):
    invalid = root / label
    shutil.copytree(source, invalid)
    operations = invalid / "operation.csv"
    with operations.open(encoding="utf-8", newline="") as file:
        rows = list(csv.reader(file))
    # Leave the first operation valid so a rejected later row proves rollback.
    rows[2][rows[0].index(column)] = str(value)
    with operations.open("w", encoding="utf-8", newline="") as file:
        csv.writer(file).writerows(rows)
    failed_database = root / f"{label}.db"
    expect_rejection(lambda: load(invalid, failed_database), reason)
    with closing(sqlite3.connect(failed_database)) as conn:
        if conn.execute("SELECT 1 FROM sqlite_schema WHERE name = 'part'").fetchone():
            raise ValueError("A failed fresh import left its tables behind")
    print(f"{label}: valid earlier rows rolled back with the rejected row.")


def main():
    with TemporaryDirectory(prefix="rheinwerk-integrity-") as directory:
        root = Path(directory)
        source, database = root / "data", root / "pilot.db"
        generate(source, 42)
        load(source, database)
        with closing(sqlite3.connect(database)) as conn:
            snapshot = list(conn.iterdump())
            load(source, database)
            if list(conn.iterdump()) != snapshot:
                raise ValueError("Replay changed the database contents")
            print("Replay check: all stored rows match the first import.")

        invalid_import(source, root, "unknown-part", "part_id", 999999, "FOREIGN KEY")
        invalid_import(source, root, "reversed-time", "finished_s", -1, "CHECK constraint failed")

        action_id = "fixture-check"
        create_action(database, action_id, "pilot-01", "machining", "Maintenance", "Trial a better fixture")
        expect_rejection(lambda: set_status(database, action_id, "completed"), "Follow reported")
        set_status(database, action_id, "assigned")
        set_status(database, action_id, "in_progress")
        set_status(database, action_id, "in_progress")
        with closing(sqlite3.connect(database)) as conn:
            entries = conn.execute("""
                SELECT old_status, new_status FROM action_history
                WHERE action_id = ? ORDER BY history_id
            """, (action_id,)).fetchall()
            if entries != [("reported", "assigned"), ("assigned", "in_progress")]:
                raise ValueError("Expected exactly two audit entries")
        show_history(database, action_id)
        print("History check: two valid changes, no entry for the rejected or repeated change.")


if __name__ == "__main__":
    main()
