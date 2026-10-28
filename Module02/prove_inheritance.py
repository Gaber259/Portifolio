"""Prove both inheritance alternatives using isolated in-memory SQLite databases.

Run from the portfolio root: uv run python Module02/prove_inheritance.py
Writes only to the terminal. Does not open or modify legacy.db.
"""

from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent


def new_database(filename):
    connection = sqlite3.connect(':memory:')
    connection.executescript((HERE / filename).read_text(encoding='utf-8'))
    assert connection.execute('PRAGMA foreign_keys').fetchone() == (1,)
    return connection


def expect_rejection(connection, label, sql):
    """Roll back each attempted change so every proof has a stable baseline."""
    connection.execute('SAVEPOINT proof_case')
    error = None
    try:
        connection.execute(sql)
    except sqlite3.IntegrityError as exc:
        error = str(exc)
    finally:
        connection.execute('ROLLBACK TO proof_case')
        connection.execute('RELEASE proof_case')
    assert error is not None, f'Unexpectedly accepted: {label}'
    print(f'PASS: {label}\n  SQL: {sql}\n  Rejected: {error}')


def check_database(connection):
    assert connection.execute('PRAGMA integrity_check').fetchall() == [('ok',)]
    assert connection.execute('PRAGMA foreign_key_check').fetchall() == []


def prove_single_table():
    connection = new_database('inheritance-single-table.sql')
    try:
        print('\nALTERNATIVE A: single-table inheritance')
        seed = '''INSERT INTO machine VALUES
            (1, 'SN-GEN-1', 'Gütersloh', '2021-01-01', 'generic', NULL, NULL, NULL, NULL),
            (2, 'SN-CNC-2', 'Gütersloh', '2021-01-01', 'cnc_mill', 3, 12000, NULL, NULL),
            (3, 'SN-INJ-3', 'Bielefeld', '2021-01-01', 'injection_molder', NULL, NULL, 800, 40);'''
        connection.execute(seed)
        connection.commit()
        print('Seed SQL:', seed)
        observed = connection.execute('SELECT machine_id, machine_type FROM machine ORDER BY machine_id').fetchall()
        assert observed == [(1, 'generic'), (2, 'cnc_mill'), (3, 'injection_molder')]
        print('PASS: generic machine and both subtypes accepted:', observed)

        cases = [
            ('unknown discriminator', "UPDATE machine SET machine_type='lathe' WHERE machine_id=1"),
            ('NULL discriminator', 'UPDATE machine SET machine_type=NULL WHERE machine_id=1'),
            ('missing CNC attributes on insert', "INSERT INTO machine(machine_id, serial_no, site, installed, machine_type) VALUES(4, 'SN-CNC-4', 'Gütersloh', '2021-01-01', 'cnc_mill')"),
            ('missing injection-molder attribute', 'UPDATE machine SET clamp_force_kn=NULL WHERE machine_id=3'),
            ('CNC row also carries injection-molder attributes', 'UPDATE machine SET clamp_force_kn=800, screw_diameter_mm=40 WHERE machine_id=2'),
            ('injection-molder row also carries CNC attributes', 'UPDATE machine SET axis_count=3, spindle_rpm=12000 WHERE machine_id=3'),
            ('generic machine carries subtype attributes', 'UPDATE machine SET axis_count=3 WHERE machine_id=1'),
            ('zero axis count', 'UPDATE machine SET axis_count=0 WHERE machine_id=2'),
            ('nonnumeric spindle speed', "UPDATE machine SET spindle_rpm='fast' WHERE machine_id=2"),
            ('negative clamp force', 'UPDATE machine SET clamp_force_kn=-1 WHERE machine_id=3'),
            ('nonnumeric screw diameter', "UPDATE machine SET screw_diameter_mm='wide' WHERE machine_id=3"),
            ('duplicate inherited serial number', "UPDATE machine SET serial_no='SN-CNC-2' WHERE machine_id=1"),
        ]
        for label, sql in cases:
            expect_rejection(connection, label, sql)
        check_database(connection)
        print('PASS: integrity_check=ok; foreign_key_check returned no rows.')
        return observed, len(cases)
    finally:
        connection.close()


def prove_separate_tables():
    connection = new_database('inheritance-separate-tables.sql')
    try:
        print('\nALTERNATIVE B: separate parent and subtype tables')
        seed = '''INSERT INTO machine VALUES
            (1, 'SN-GEN-1', 'Gütersloh', '2021-01-01'),
            (2, 'SN-CNC-2', 'Gütersloh', '2021-01-01'),
            (3, 'SN-INJ-3', 'Bielefeld', '2021-01-01');
            INSERT INTO cnc_mill VALUES(2, 3, 12000);
            INSERT INTO injection_molder VALUES(3, 800, 40);'''
        connection.executescript(seed)
        print('Seed SQL:', seed)
        query = '''SELECT m.machine_id,
            CASE WHEN c.machine_id IS NOT NULL THEN 'cnc_mill'
                 WHEN i.machine_id IS NOT NULL THEN 'injection_molder'
                 ELSE 'generic' END AS machine_type
            FROM machine m
            LEFT JOIN cnc_mill c ON c.machine_id=m.machine_id
            LEFT JOIN injection_molder i ON i.machine_id=m.machine_id
            ORDER BY m.machine_id'''
        observed = connection.execute(query).fetchall()
        assert observed == [(1, 'generic'), (2, 'cnc_mill'), (3, 'injection_molder')]
        print('Reconstruction SQL:', query)
        print('PASS: generic machine and both subtypes accepted:', observed)

        cases = [
            ('orphan CNC child', 'INSERT INTO cnc_mill VALUES(999, 3, 12000)'),
            ('orphan injection-molder child', 'INSERT INTO injection_molder VALUES(999, 800, 40)'),
            ('CNC machine inserted into injection-molder subtype', 'INSERT INTO injection_molder VALUES(2, 800, 40)'),
            ('injection molder inserted into CNC subtype', 'INSERT INTO cnc_mill VALUES(3, 3, 12000)'),
            ('CNC child ID updated to injection-molder ID', 'UPDATE cnc_mill SET machine_id=3 WHERE machine_id=2'),
            ('injection-molder child ID updated to CNC ID', 'UPDATE injection_molder SET machine_id=2 WHERE machine_id=3'),
            ('duplicate child ID', 'INSERT INTO cnc_mill VALUES(2, 5, 18000)'),
            ('missing required CNC attribute', 'UPDATE cnc_mill SET axis_count=NULL WHERE machine_id=2'),
            ('zero axis count', 'UPDATE cnc_mill SET axis_count=0 WHERE machine_id=2'),
            ('nonnumeric spindle speed', "UPDATE cnc_mill SET spindle_rpm='fast' WHERE machine_id=2"),
            ('negative clamp force', 'UPDATE injection_molder SET clamp_force_kn=-1 WHERE machine_id=3'),
            ('nonnumeric screw diameter', "UPDATE injection_molder SET screw_diameter_mm='wide' WHERE machine_id=3"),
            ('duplicate inherited serial number', "UPDATE machine SET serial_no='SN-CNC-2' WHERE machine_id=1"),
            ('referenced parent ID changed without updating child', 'UPDATE machine SET machine_id=22 WHERE machine_id=2'),
        ]
        for label, sql in cases:
            expect_rejection(connection, label, sql)

        connection.execute('DELETE FROM machine WHERE machine_id=2')
        assert connection.execute('SELECT * FROM cnc_mill').fetchall() == []
        assert connection.execute('SELECT machine_id FROM injection_molder').fetchall() == [(3,)]
        print('PASS: DELETE FROM machine WHERE machine_id=2 cascaded to its CNC row and left the injection molder intact.')
        check_database(connection)
        print('PASS: integrity_check=ok; foreign_key_check returned no rows.')
        return observed, len(cases)
    finally:
        connection.close()


if __name__ == '__main__':
    print('Module 2 Task 4: executable inheritance proof')
    print('SQLite version:', sqlite3.sqlite_version)
    print('All data below are small synthetic test fixtures, not migrated legacy data.')
    print('Both alternatives run in separate in-memory databases; legacy.db is never opened.')
    single, single_count = prove_single_table()
    separate, separate_count = prove_separate_tables()
    assert single == separate
    print('\nPASS: both alternatives reconstruct the same three machine identities and subtype memberships.')
    print(f'PASS: {single_count + separate_count} invalid changes rejected ({single_count} single-table; {separate_count} separate-table).')
