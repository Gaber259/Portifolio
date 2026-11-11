"""Execute anomaly, decomposition, boundary, and report-refresh proofs safely."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sqlite3
from tempfile import TemporaryDirectory

from lab import HERE, REPORT_SELECT, build, connect, digest, named_queries, oracle, preflight
from refresh_report import refresh


class Evidence:
    def __init__(self, title):
        self.lines = [title, f'Python {platform.python_version()}; SQLite {sqlite3.sqlite_version}', '']
        self.checks = 0

    def note(self, value):
        self.lines.append(str(value))

    def check(self, condition, label):
        if not condition:
            raise AssertionError(label)
        self.checks += 1
        self.note('PASS: ' + label)

    def sql(self, conn, sql, params=()):
        self.note('SQL: ' + sql.strip())
        if params:
            self.note('PARAMETERS: ' + repr(params))
        cur = conn.execute(sql, params)
        rows = cur.fetchall()
        self.note('RESULT: ' + repr(rows[:10]))
        if len(rows) > 10:
            self.note(f'Output truncated in log only; {len(rows)} rows verified.')
        if cur.rowcount >= 0:
            self.note('ROWS TOUCHED: ' + str(cur.rowcount))
        return rows

    def reject(self, conn, sql, fragment):
        self.note('EXPECTED ERROR SQL: ' + sql)
        conn.execute('SAVEPOINT expected_rejection')
        try:
            try:
                conn.execute(sql)
            except sqlite3.Error as exc:
                self.note('ERROR: ' + str(exc))
                self.check(fragment in str(exc), 'expected constraint rejection')
            else:
                raise AssertionError('Statement unexpectedly accepted')
        finally:
            conn.execute('ROLLBACK TO expected_rejection')
            conn.execute('RELEASE expected_rejection')


def anomalies(folder):
    e = Evidence('Round 2: update, insert, and delete anomalies')
    statements = named_queries('anomalies.sql')
    for name, sql in statements.items():
        conn = sqlite3.connect(':memory:')
        try:
            conn.executescript((HERE / 'flat5.sql').read_text(encoding='utf-8'))
            e.note('EXPERIMENT: ' + name + ' (fresh five-row table)')
            e.sql(conn, sql)
            e.sql(conn, 'SELECT * FROM flat5 ORDER BY job_id,part_no')
            if name == 'update_anomaly':
                e.check(conn.execute("SELECT COUNT(DISTINCT site) FROM flat5 WHERE machine_id='cnc-01'").fetchone() == (2,),
                        'one copied site changed; the machine now has conflicting sites')
            elif name == 'insert_anomaly':
                e.check(conn.execute("SELECT job_id,machine_id FROM flat5 WHERE part_no='P-0099'").fetchone() == (None,None),
                        'new part requires an incomplete job-part row in the permissive flat table')
            else:
                e.check(conn.execute("SELECT COUNT(*) FROM flat5 WHERE part_no='P-0002'").fetchone() == (0,),
                        'deleting job 1 loses the last copy of P-0002 price 7.00')
        finally:
            conn.close()
    first = sqlite3.connect(folder / 'sessions.db', isolation_level=None)
    second = sqlite3.connect(folder / 'sessions.db', isolation_level=None)
    try:
        first.executescript((HERE / 'flat5.sql').read_text(encoding='utf-8'))
        e.note('TWO CONNECTIONS: second reads old data, then writers commit sequentially.')
        e.sql(second, "SELECT job_id,site FROM flat5 WHERE machine_id='cnc-01'")
        n = first.execute("UPDATE flat5 SET site='Bielefeld' WHERE machine_id='cnc-01'").rowcount
        e.check(n == 3, 'complete machine move updates all three copied rows')
        e.sql(second, "UPDATE flat5 SET site='Münster' WHERE job_id=3")
        sites = e.sql(first, "SELECT site,COUNT(*) FROM flat5 WHERE machine_id='cnc-01' GROUP BY site")
        e.check(len(sites) == 2, 'later partial application edit reintroduces inconsistent sites')
        e.note('SQLite serialized these writes. Two complete machine-wide updates would instead leave the last committed site in all three rows.')
    finally:
        second.close()
        first.close()
    return e


def decomposition(conn):
    e = Evidence('Round 3: decomposition and full reconstruction')
    counts = {t: conn.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]
              for t in ['flat_jobpart','machine','part','job','job_part','report_jobpart']}
    e.note('COUNTS: ' + repr(counts))
    e.check(counts == dict(flat_jobpart=200000,machine=50,part=10,job=20000,job_part=200000,report_jobpart=200000), 'all expected row counts')
    e.check(conn.execute('PRAGMA foreign_keys').fetchone() == (1,), 'foreign keys enabled during decomposition')
    e.check(e.sql(conn, 'PRAGMA foreign_key_check') == [], 'no orphan references')
    e.check(e.sql(conn, 'PRAGMA integrity_check') == [('ok',)], 'SQLite integrity_check')
    prices = e.sql(conn, 'SELECT part_no,part_price FROM part ORDER BY part_no')
    e.check(prices == [(f'P-{k+1:04d}', float(5+k)) for k in range(1,11)], 'only k=1..10 is generated: P-0002 through P-0011')
    e.check(e.sql(conn, 'SELECT COUNT(*) FROM (SELECT machine_id FROM flat_jobpart GROUP BY machine_id HAVING COUNT(DISTINCT technician)>1)') == [(50,)],
            'all 50 machines have multiple technicians; sample-only machine -> technician is false')
    e.check(e.sql(conn, 'SELECT COUNT(*) FROM (SELECT technician FROM flat_jobpart GROUP BY technician HAVING COUNT(DISTINCT machine_id)>1)') == [(7,)],
            'all seven technicians work on multiple machines; technician -> machine is false')
    flat_select = 'SELECT job_id,machine_id,site,technician,part_no,CAST(part_price AS REAL),done_on FROM flat_jobpart'
    for left, right in [(flat_select, REPORT_SELECT), (REPORT_SELECT, flat_select)]:
        e.check(e.sql(conn, f'SELECT COUNT(*) FROM ({left} EXCEPT {right})') == [(0,)], 'no missing or extra reconstructed tuples')
    e.check(conn.execute('SELECT COUNT(*) FROM (SELECT job_id,part_no FROM flat_jobpart GROUP BY job_id,part_no HAVING COUNT(*)<>1)').fetchone() == (0,),
            'source candidate keys are unique, so equal counts and two-way EXCEPT also preserve multiplicity')
    queries = named_queries()
    normal = conn.execute(queries['normalized']).fetchall()
    report = conn.execute(queries['report']).fetchall()
    expected = oracle()
    e.check(sorted(normal) == sorted(report) == expected, 'both dashboard results equal the independent integer-cents oracle')
    e.check(len(normal) == 350 and sum(row[-1] for row in normal) == 722610.0, 'dashboard: 350 groups and total 722610.00')
    e.note('Dashboard SHA256: ' + digest(normal))
    e.note('First five groups: ' + repr(sorted(normal)[:5]))
    e.reject(conn, "INSERT INTO job_part VALUES(999999,'P-0002')", 'FOREIGN KEY')
    e.reject(conn, "INSERT INTO job_part VALUES(1,'P-0002')", 'UNIQUE')
    e.reject(conn, "INSERT INTO machine VALUES(NULL,'New site')", 'NOT NULL')
    conn.execute('SAVEPOINT catalog_example')
    e.sql(conn, "INSERT INTO part VALUES('P-0099',12)")
    e.check(conn.execute("SELECT COUNT(*) FROM job_part WHERE part_no='P-0099'").fetchone() == (0,), 'normalized catalog accepts an unused part without a fake job')
    e.check(conn.execute('SELECT COUNT(*) FROM part WHERE part_price=12').fetchone() == (2,), 'distinct part numbers may share a price; price -> part is not a domain rule')
    e.sql(conn, 'DELETE FROM job_part WHERE job_id=1')
    e.sql(conn, 'DELETE FROM job WHERE job_id=1')
    e.check(conn.execute('SELECT COUNT(*) FROM part').fetchone() == (11,), 'deleting a job does not delete the independent part catalog')
    conn.execute('ROLLBACK TO catalog_example')
    conn.execute('RELEASE catalog_example')
    # Small inconsistent source: SELECT DISTINCT cannot resolve conflicting job facts.
    broken = connect(':memory:')
    try:
        broken.executescript((HERE / 'setup.sql').read_text(encoding='utf-8').split('WITH RECURSIVE')[0])
        broken.executemany('INSERT INTO flat_jobpart VALUES(?,?,?,?,?,?,?)', [
            (1,'cnc-01','A','tech-0','P-0001','6.00','2026-03-01'),
            (1,'cnc-01','A','tech-1','P-0002','7.00','2026-03-01')])
        broken.commit()
        try:
            preflight(broken)
        except ValueError as exc:
            e.note('PREFLIGHT: ' + str(exc))
            e.check(str(exc) == 'job attributes conflict', 'conflicting technician caught before migration')
        else:
            raise AssertionError('FD conflict missed')
        try:
            broken.executescript((HERE / 'normalize.sql').read_text(encoding='utf-8'))
        except sqlite3.IntegrityError as exc:
            e.note('RAW DECOMPOSITION ERROR: ' + str(exc))
            broken.rollback()
            e.check('UNIQUE constraint failed: job.job_id' in str(exc), 'DISTINCT still produces conflicting job keys')
        else:
            raise AssertionError('Broken decomposition accepted')
        e.check(broken.execute("SELECT COUNT(*) FROM sqlite_master WHERE name IN ('machine','part','job','job_part')").fetchone() == (0,), 'failed transactional decomposition leaves no partial normalized tables')
        broken.execute("UPDATE flat_jobpart SET technician='tech-0',part_price='not-money'")
        broken.commit()
        try:
            preflight(broken)
        except ValueError as exc:
            e.check(str(exc) == 'invalid price text', 'bad price rejected before SQLite CAST could silently produce zero')
        else:
            raise AssertionError('Malformed price accepted')
    finally:
        broken.close()
    return e


def boundaries():
    e = Evidence('Dashboard boundary fixture: exact cutoff and no implicit upper limit')
    conn = connect(':memory:')
    try:
        conn.executescript((HERE / 'setup.sql').read_text(encoding='utf-8').split('WITH RECURSIVE')[0])
        conn.executescript((HERE / 'normalize.sql').read_text(encoding='utf-8'))
        conn.executemany('INSERT INTO machine VALUES(?,?)', [('m1','A'),('m2','Empty')])
        conn.executemany('INSERT INTO part VALUES(?,?)', [('p1',6),('p2',6)])
        conn.executemany('INSERT INTO job VALUES(?,?,?,?)', [(i,'m1','t1',d) for i,d in enumerate(
            ['2026-02-28','2026-03-01','2026-03-31','2026-04-01'],1)])
        conn.executemany('INSERT INTO job_part VALUES(?,?)', [(1,'p1'),(2,'p1'),(2,'p2'),(3,'p1'),(4,'p1')])
        conn.execute("INSERT INTO job VALUES(5,'m2','t2','2026-03-01')")
        conn.execute('CREATE TABLE report_jobpart AS ' + REPORT_SELECT)
        q = named_queries()
        for name in ['normalized','report']:
            rows = e.sql(conn, q[name])
            e.check(rows == [('m1','A','t1',24.0)], name + ': excludes Feb 28, includes March 1 and April 1, counts equal-priced distinct parts, omits empty jobs')
    finally:
        conn.close()
    return e


def refresh_checks(conn):
    e = Evidence('Round 6: staleness, atomic refresh, failure rollback, and recovery')
    e.sql(conn, "UPDATE machine SET site='Bielefeld' WHERE machine_id='cnc-02'")
    conn.commit()
    e.check(e.sql(conn, "SELECT DISTINCT site FROM report_jobpart WHERE machine_id='cnc-02'") == [('Gütersloh',)], 'copied report remains stale after normalized fact changes')
    first = refresh(conn)
    e.note('REFRESH RESULT: ' + repr(first))
    e.check(e.sql(conn, "SELECT site,COUNT(*) FROM report_jobpart WHERE machine_id='cnc-02' GROUP BY site") == [('Bielefeld',4000)], 'refresh updates all 4000 copies')
    e.check(conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='ix_report_machine'").fetchone() == (1,), 'refresh preserves the reporting index')
    q = named_queries()
    e.check(digest(conn.execute(q['normalized']).fetchall()) == digest(conn.execute(q['report']).fetchall()), 'refreshed report equals live normalized query')
    old_digest = digest(conn.execute('SELECT * FROM report_jobpart').fetchall())
    old_meta = conn.execute('SELECT * FROM report_meta').fetchall()
    conn.executescript("CREATE TRIGGER simulated_failure BEFORE INSERT ON report_jobpart BEGIN SELECT RAISE(ABORT,'simulated refresh failure'); END;")
    try:
        refresh(conn)
    except sqlite3.IntegrityError as exc:
        e.note('REFRESH FAILURE: ' + str(exc))
        e.check(str(exc) == 'simulated refresh failure', 'injected failure interrupts the rebuild')
    else:
        raise AssertionError('Expected refresh failure did not occur')
    e.check(digest(conn.execute('SELECT * FROM report_jobpart').fetchall()) == old_digest, 'failed rebuild rolls DELETE back and preserves every prior report row')
    e.check(conn.execute('SELECT * FROM report_meta').fetchall() == old_meta, 'failed rebuild preserves last-successful refresh metadata')
    conn.execute('DROP TRIGGER simulated_failure')
    conn.execute("UPDATE machine SET site='Gütersloh' WHERE machine_id='cnc-02'")
    conn.commit()
    refresh(conn)
    e.check(sorted(conn.execute(q['report']).fetchall()) == oracle(), 'recovery restores the original report and independent expected totals')
    return e


def main():
    with TemporaryDirectory(prefix='module05-proof-') as folder:
        folder = Path(folder)
        conn = connect(folder / 'normalize.db')
        try:
            build(conn)
            sections = {'anomaly-results.txt': anomalies(folder), 'normalization-results.txt': decomposition(conn),
                        'boundary-results.txt': boundaries(), 'refresh-results.txt': refresh_checks(conn)}
        finally:
            conn.close()
    for name, e in sections.items():
        e.note(f'COMPLETE: {e.checks} checks passed.')
        (HERE / name).write_text('\n'.join(e.lines) + '\n', encoding='utf-8')
    result = {'run_utc':datetime.now(timezone.utc).isoformat(), 'python':platform.python_version(),
              'sqlite':sqlite3.sqlite_version, 'checks':{name:e.checks for name,e in sections.items()},
              'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in sorted(HERE.iterdir()) if p.suffix in {'.sql','.py'}}}
    (HERE / 'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(f"PASS: {sum(result['checks'].values())} checks; no existing database was changed")


if __name__ == '__main__':
    main()
