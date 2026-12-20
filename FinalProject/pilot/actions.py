"""Record an improvement action and review its status history."""

import argparse
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

ACTION_SCHEMA = Path(__file__).with_name("actions.sql").read_text(encoding="utf-8")


@contextmanager
def action_database(database, *, write=False):
    uri = database.resolve().as_uri() + ("?mode=rw" if write else "?mode=ro")
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        if conn.execute("SELECT 1 FROM shift LIMIT 1").fetchone() is None:
            raise ValueError("Load a pilot shift first.")
        with conn:
            if write:
                # Install the action tables on first use, including for previously loaded pilots.
                conn.executescript("BEGIN IMMEDIATE;\n" + ACTION_SCHEMA)
            yield conn


def create_action(database, action_id, shift_id, station, owner, description):
    with action_database(database, write=True) as conn:
        conn.execute("""
            INSERT INTO improvement_action (action_id, shift_id, station, owner, description)
            VALUES (?, ?, ?, ?, ?)
        """, (action_id, shift_id, station, owner, description))


def set_status(database, action_id, status):
    with action_database(database, write=True) as conn:
        changed = conn.execute(
            "UPDATE improvement_action SET status = ? WHERE action_id = ?", (status, action_id)
        )
        if changed.rowcount == 0:
            raise ValueError(f"No action with ID {action_id}")


def show_history(database, action_id):
    with action_database(database) as conn:
        if conn.execute("SELECT 1 FROM sqlite_schema WHERE name = 'improvement_action'").fetchone() is None:
            raise ValueError("Create an improvement action first.")
        action = conn.execute("""
            SELECT shift_id, station, owner, status, description
            FROM improvement_action WHERE action_id = ?
        """, (action_id,)).fetchone()
        if action is None:
            raise ValueError(f"No action with ID {action_id}")
        history = conn.execute("""
            SELECT changed_at, old_status, new_status
            FROM action_history WHERE action_id = ? ORDER BY history_id
        """, (action_id,)).fetchall()
    shift_id, station, owner, status, description = action
    print(f"{action_id} | {shift_id} | {station} | owner: {owner} | status: {status}")
    print(description)
    for changed_at, previous, current in history:
        print(f"  {changed_at}  {previous} -> {current}")
    if not history:
        print("  No status changes recorded.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create")
    create.add_argument("database", type=Path)
    create.add_argument("action_id")
    create.add_argument("shift_id")
    create.add_argument("station")
    create.add_argument("owner")
    create.add_argument("description")
    change = commands.add_parser("status")
    change.add_argument("database", type=Path)
    change.add_argument("action_id")
    change.add_argument("status")
    history = commands.add_parser("history")
    history.add_argument("database", type=Path)
    history.add_argument("action_id")
    args = parser.parse_args()
    try:
        if args.command == "create":
            create_action(args.database, args.action_id, args.shift_id, args.station, args.owner, args.description)
            print(f"Created {args.action_id} as reported.")
        elif args.command == "status":
            set_status(args.database, args.action_id, args.status)
            print(f"{args.action_id} is {args.status}.")
        else:
            show_history(args.database, args.action_id)
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
