"""Run a local SQL-injection exercise without changing an existing database.

Uses warehouse.db read-only when present; otherwise rebuilds the course fixture
in memory from setup.sql. This intentionally vulnerable function is a lab example.
"""

from pathlib import Path
import platform
import sqlite3

HERE = Path(__file__).resolve().parent


def vulnerable(conn: sqlite3.Connection, name: str) -> list[tuple]:
    """Intentionally unsafe: user text becomes part of SQL syntax."""
    sql = f"SELECT customer_id, name FROM customer WHERE name = '{name}'"
    return conn.execute(sql).fetchall()


def safe(conn: sqlite3.Connection, name: str) -> list[tuple]:
    """A bound value is data, including any quotes or SQL-looking text."""
    return conn.execute(
        "SELECT customer_id, name FROM customer WHERE name = ?", (name,)
    ).fetchall()


def main() -> None:
    database = HERE / "warehouse.db"
    if database.exists():
        conn = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
        source = "existing warehouse.db (read-only)"
    else:
        conn = sqlite3.connect(":memory:")
        conn.executescript((HERE / "setup.sql").read_text(encoding="utf-8"))
        source = "isolated in-memory warehouse rebuilt from setup.sql"

    try:
        print("Module 3: injection drill")
        print(f"Python {platform.python_version()}; SQLite {sqlite3.sqlite_version}")
        print("Source:", source)
        total = conn.execute("SELECT COUNT(*) FROM customer").fetchone()[0]
        print("Customer rows:", total)

        ordinary = "Customer 1"
        ordinary_result = vulnerable(conn, ordinary)
        assert ordinary_result == safe(conn, ordinary) == [(1, ordinary)]
        print("Normal input:", repr(ordinary), "->", ordinary_result)

        apostrophe = "O'Brien"
        try:
            vulnerable(conn, apostrophe)
        except sqlite3.OperationalError as exc:
            print("Vulnerable apostrophe input:", repr(apostrophe), "->", exc)
        else:
            raise AssertionError("The vulnerable apostrophe example did not fail")

        payload = "' OR '1'='1"
        injected = vulnerable(conn, payload)
        assert len(injected) == total
        print("Injection payload:", repr(payload))
        print("Injected query returns:", len(injected), "rows; first three:", injected[:3])

        safe_payload = safe(conn, payload)
        assert safe_payload == []
        print("Bound payload returns:", safe_payload)
        print("Bound apostrophe returns:", safe(conn, apostrophe))

        # Positive proof: a legitimate name containing a quote can be found.
        # This separate fixture is the only database modified by this check.
        with sqlite3.connect(":memory:") as fixture:
            fixture.execute("CREATE TABLE customer(customer_id INTEGER PRIMARY KEY, name TEXT)")
            fixture.execute("INSERT INTO customer VALUES (?, ?)", (1, apostrophe))
            found = safe(fixture, apostrophe)
            assert found == [(1, apostrophe)]
            print("Bound apostrophe in separate positive fixture:", found)
        fixture.close()
        print("PASS: ordinary lookup, apostrophe failure, tautology and bound-parameter checks")
        print("No existing database was modified.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
