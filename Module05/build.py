"""Create a new Module 5 practice database without replacing existing data."""
import argparse
import json
from pathlib import Path
import sqlite3
from lab import HERE, build, connect


def initialize(path):
    path = Path(path).resolve()
    with path.open('xb'):
        pass
    conn = None
    try:
        conn = connect(path)
        counts = build(conn)
        conn.close()
        return counts
    except Exception:
        if conn is not None:
            conn.close()
        path.unlink()  # Only the new file exclusively created above.
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=HERE / 'normalize.db')
    args = parser.parse_args()
    try:
        print(json.dumps(initialize(args.db), indent=2))
    except FileExistsError:
        parser.exit(1, 'Database already exists; choose a new --db path. No data was replaced.\n')
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f'Setup failed: {exc}\n')


if __name__ == '__main__':
    main()
