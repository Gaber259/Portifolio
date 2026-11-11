# Task 4 — access control

## Executed Windows demonstration

[verify.py](verify.py) creates a disposable database, populates the six sample readings, and creates `machine_health` before changing access settings. No existing practice file's permissions are changed.

The relevant Python operations are:

```python
original_mode = stat.S_IMODE(database.stat().st_mode)
try:
    os.chmod(database, 0o444)
    # A new connection attempts DELETE FROM reading and receives SQLITE_READONLY.
finally:
    os.chmod(database, original_mode)

conn = sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True)
```

On Windows, `os.chmod` changes the read-only attribute; it does not configure per-user NTFS permissions. The test confirms that attribute is set and records the rejected write. Proper separation between Windows accounts requires ACLs on the database and its containing directory. [Python os.chmod documentation](https://docs.python.org/3.14/library/os.html#os.chmod).

After restoring the writable file, a `mode=ro` connection reads all six rows but rejects DELETE. A writable connection with `PRAGMA query_only=ON` also rejects DELETE; turning it off permits writes again. Connection-level restrictions are useful for a reporting program, but an account that can write the file can open another connection. [SQLite URI mode](https://www.sqlite.org/uri.html).

| Test | Actual outcome |
| --- | --- |
| Read `machine_health` | Two aggregated rows, six readings total |
| Write with file read-only | `attempt to write a readonly database` |
| Restore original file setting | Succeeded |
| Read using `mode=ro` | Count 6 |
| DELETE using `mode=ro` | `attempt to write a readonly database` |
| Read base table through the same connection | Succeeded: sensor count 2 |
| DELETE with `query_only=ON` | `attempt to write a readonly database` |
| Restore `query_only=OFF` and update | Succeeded |
| Attempt SQLite `GRANT` | `near "GRANT": syntax error` |

Exact commands and outcomes are in [access-results.txt](access-results.txt).

## Equivalent course commands for Unix

These shell commands are provided for an ordinary Unix account; they were not executed on this Windows host. They assume the view has already been created by the initializer. `chmod 644` restores the mode used in the course example; for a real existing file, save and restore its actual original mode instead.

```sh
chmod 444 Module04/edge.db
sqlite3 'file:Module04/edge.db?mode=ro' 'SELECT COUNT(*) FROM reading;'
sqlite3 'file:Module04/edge.db?mode=ro' 'DELETE FROM reading;'
chmod 644 Module04/edge.db
```

The expected count is 6 after the sample ingestion; DELETE must fail for the read-only connection. File permissions must also account for directory access, journal/WAL files, and whether the process has elevated privileges. A read-only attribute or permission bit is not protection against an owner who can restore write access.

## Comparison with PostgreSQL

PostgreSQL authenticates roles and can grant a reporting role SELECT on a view while withholding access to underlying tables through an appropriate privilege setup. SQLite has no server role system, so this single-gateway example relies on trusted application code, operating-system account permissions, and deliberately read-only connections. A view organises the report but does not hide base tables from someone who can open the whole SQLite file. For a multi-tenant web app, file permissions alone cannot distinguish tenants using the same service account; tenant-aware application authorization and suitable database isolation are also needed. [PostgreSQL privileges](https://www.postgresql.org/docs/current/ddl-priv.html).
