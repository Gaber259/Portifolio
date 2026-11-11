"""Reproduce the Module 3 plan safari on an isolated Module 2 fixture.

Predictions are hypotheses to compare with the actual query plans.
The script never opens or changes the user's Module02/legacy.db.
"""

from pathlib import Path
import platform
import sqlite3

ROOT = Path(__file__).resolve().parent.parent
QUERIES = {
    "technician equality": "SELECT * FROM maint_job WHERE technician = 'Beier'",
    "machine equality": "SELECT * FROM machine WHERE machine_name = 'cnc-02'",
    "leading wildcard": "SELECT * FROM maint_job WHERE technician LIKE '%ei%'",
    "function wrapper": "SELECT * FROM maint_job WHERE lower(technician) = 'beier'",
}


def show_plan(conn: sqlite3.Connection, query: str) -> list[tuple]:
    print("SQL:", query)
    for row in conn.execute("EXPLAIN QUERY PLAN " + query):
        print("PLAN:", row)
    result = conn.execute(query).fetchall()
    print("RESULT:", result)
    return result


def main() -> None:
    print("Module 3: plan safari")
    print(f"Python {platform.python_version()}; SQLite {sqlite3.sqlite_version}")
    print("Isolated in-memory copy built from Module02/setup_legacy.sql.")
    print("Predictions recorded before executing the plans:")
    print("Before index: SCAN for all four queries; machine_name has no primary key/index.")
    print("After ix_job_tech: SEARCH for technician equality; SCAN for the other three.")
    print("SELECT * needs columns outside ix_job_tech, so equality will not be covering.")
    print("Covering demo: SELECT a is covering; SELECT a,b requires a table lookup.")
    print("Clause-order prediction: aggregate alias in WHERE fails; HAVING works.")
    print("SQLite-specific prediction: a non-aggregate SELECT alias may work in WHERE.")

    conn = sqlite3.connect(":memory:", cached_statements=0)
    try:
        conn.executescript((ROOT / "Module02" / "setup_legacy.sql").read_text(encoding="utf-8"))
        print("\nBEFORE INDEX")
        baseline = {label: show_plan(conn, query) for label, query in QUERIES.items()}
        conn.execute("CREATE INDEX ix_job_tech ON maint_job(technician)")
        print("\nAFTER CREATE INDEX ix_job_tech ON maint_job(technician)")
        for label, query in QUERIES.items():
            assert show_plan(conn, query) == baseline[label]

        print("\nCOVERING DEMO")
        conn.executescript("""
            CREATE TABLE t(a INTEGER, b TEXT);
            CREATE INDEX i ON t(a);
            INSERT INTO t VALUES (1, 'one'), (2, 'two');
        """)
        show_plan(conn, "SELECT a FROM t WHERE a = 1")
        show_plan(conn, "SELECT a, b FROM t WHERE a = 1")

        print("\nCLAUSE-ORDER COUNTEREXAMPLE")
        invalid = "SELECT technician, COUNT(*) AS jobs FROM maint_job WHERE jobs > 1 GROUP BY technician"
        print("SQL:", invalid)
        try:
            conn.execute(invalid).fetchall()
        except sqlite3.OperationalError as exc:
            print("ERROR:", exc)
        else:
            raise AssertionError("Aggregate in WHERE unexpectedly accepted")
        valid = "SELECT technician, COUNT(*) AS jobs FROM maint_job GROUP BY technician HAVING COUNT(*) > 1"
        assert show_plan(conn, valid) == [("Beier", 2)]
        alias = "SELECT upper(technician) AS tech FROM maint_job WHERE tech = 'BEIER'"
        assert show_plan(conn, alias) == [("BEIER",), ("BEIER",)]
        print("SQLite accepts the non-aggregate alias here; do not present all aliases in WHERE as an error.")
        print("PASS: index changes preserve results; covering and clause-order examples executed.")
        print("No existing legacy.db was opened or modified.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
