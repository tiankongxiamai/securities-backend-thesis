import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.getenv('HTTP_CENTRALIZED_DB', str(ROOT / 'data' / 'http_centralized.db')))

SCHEMAS = ['''CREATE TABLE IF NOT EXISTS securities (
    security_id TEXT PRIMARY KEY,
    nominal_value INTEGER NOT NULL CHECK(nominal_value >= 0),
    owner TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 0
)''']


def _migrate(con):
    # Old database files (step 0/1) have no `version` column yet.
    columns = [row[1] for row in con.execute('PRAGMA table_info(securities)')]
    if 'version' not in columns:
        con.execute('ALTER TABLE securities ADD COLUMN version INTEGER NOT NULL DEFAULT 0')


def initialize():
    """Create/migrate tables once at application start (called from app.py)."""
    with connect(write=True) as con:
        for statement in SCHEMAS:
            con.execute(statement)
        _migrate(con)


@contextmanager
def connect(write=False):
    """Open one transaction.

    write=True uses BEGIN IMMEDIATE: SQLite takes the (single, database-wide) write
    lock at the *start* of the transaction. So "read owner -> check signature ->
    update" cannot interleave with another writer. (Before step 2 the conditional
    `UPDATE ... WHERE owner=?` gave the same protection in one statement; now we
    must read the version first, so we need the lock for the whole transaction.)
    """
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(DB_PATH), timeout=10, isolation_level=None)  # we manage BEGIN/COMMIT
    con.execute('PRAGMA busy_timeout=10000')
    try:
        con.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        yield con
        con.execute('COMMIT')
    except BaseException:
        con.execute('ROLLBACK')
        raise
    finally:
        con.close()


def fetch(con, security_id):
    row = con.execute('SELECT security_id, nominal_value, owner, version FROM securities WHERE security_id=?',
                      (security_id,)).fetchone()
    return {'security_id': row[0], 'nominal_value': row[1], 'owner': row[2], 'version': row[3]} if row else None


def set_owner(con, security_id, new_owner):
    con.execute('UPDATE securities SET owner=?, version=version+1 WHERE security_id=?', (new_owner, security_id))
