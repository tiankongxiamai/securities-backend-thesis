import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from backend.audit import GENESIS, event_hash
from backend.config import AUDIT_MODE

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.getenv('HTTP_CENTRALIZED_DB', str(ROOT / 'data' / 'http_centralized.db')))
# step 5: the cash ledger is a SEPARATE database file (= a different institution)
CASH_DB_PATH = Path(os.getenv('HTTP_CENTRALIZED_CASH_DB', str(ROOT / 'data' / 'http_centralized_cash.db')))

SCHEMAS = [
    '''CREATE TABLE IF NOT EXISTS securities (
        security_id TEXT PRIMARY KEY,
        nominal_value INTEGER NOT NULL CHECK(nominal_value >= 0),
        owner TEXT NOT NULL,
        version INTEGER NOT NULL DEFAULT 0
    )''',
    # step 3: append-only ownership history (only written when AUDIT_MODE != none)
    '''CREATE TABLE IF NOT EXISTS ownership_events (
        seq INTEGER PRIMARY KEY,
        event_type TEXT NOT NULL,
        security_id TEXT NOT NULL,
        from_owner TEXT,
        to_owner TEXT,
        nominal_value INTEGER,
        price INTEGER,
        auth_message TEXT,
        signature TEXT,
        prev_hash TEXT,
        hash TEXT,
        created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
    )''',
    'CREATE INDEX IF NOT EXISTS idx_events_security ON ownership_events(security_id)',
    # step 5: open DvP offers
    '''CREATE TABLE IF NOT EXISTS offers (
        security_id TEXT PRIMARY KEY,
        seller TEXT NOT NULL, buyer TEXT NOT NULL, price INTEGER NOT NULL,
        version INTEGER NOT NULL, message TEXT NOT NULL, signature TEXT
    )''',
]
CASH_SCHEMAS = ['CREATE TABLE IF NOT EXISTS balances (account TEXT PRIMARY KEY, amount INTEGER NOT NULL CHECK(amount >= 0))']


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
    with connect(write=True, path=CASH_DB_PATH) as con:
        for statement in CASH_SCHEMAS:
            con.execute(statement)


@contextmanager
def connect(write=False, path=None):
    """Open one transaction.

    write=True uses BEGIN IMMEDIATE: SQLite takes the (single, database-wide) write
    lock at the *start* of the transaction. So "read owner -> check signature ->
    update -> append event" cannot interleave with another writer. (Before step 2 the
    conditional `UPDATE ... WHERE owner=?` gave the same protection in one statement;
    now we must read the version first, so we need the lock for the whole transaction.)
    """
    path = path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path), timeout=10, isolation_level=None)  # we manage BEGIN/COMMIT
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


def _rows(cursor):
    names = [d[0] for d in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]


def fetch(con, security_id):
    rows = _rows(con.execute('SELECT security_id, nominal_value, owner, version FROM securities WHERE security_id=?',
                             (security_id,)))
    return rows[0] if rows else None


def set_owner(con, security_id, new_owner):
    con.execute('UPDATE securities SET owner=?, version=version+1 WHERE security_id=?', (new_owner, security_id))


# ---------------------------------------------------------------- step 3: audit history
EVENT_FIELDS = ['seq', 'event_type', 'security_id', 'from_owner', 'to_owner', 'nominal_value', 'price',
                'auth_message', 'signature', 'prev_hash', 'hash']
EVENT_COLUMNS = ', '.join(EVENT_FIELDS)


def last_event(con):
    rows = _rows(con.execute(f'SELECT {EVENT_COLUMNS} FROM ownership_events ORDER BY seq DESC LIMIT 1'))
    return rows[0] if rows else None


def append_event(con, event_type, security_id, from_owner=None, to_owner=None, nominal_value=None,
                 price=None, auth_message=None, signature=None):
    """Append one event. Must run inside connect(write=True): the write lock guarantees
    that nobody else appends between "read last hash" and "insert"."""
    if AUDIT_MODE == 'none':
        return
    last = last_event(con)
    ev = dict(seq=(last['seq'] + 1) if last else 1, event_type=event_type, security_id=security_id,
              from_owner=from_owner, to_owner=to_owner, nominal_value=nominal_value, price=price,
              auth_message=auth_message, signature=signature, prev_hash=None, hash=None)
    if AUDIT_MODE == 'hashchain':
        ev['prev_hash'] = last['hash'] if last else GENESIS
        ev['hash'] = event_hash(ev)
    con.execute(f'INSERT INTO ownership_events ({EVENT_COLUMNS}) VALUES ({",".join("?" * len(EVENT_FIELDS))})',
                [ev[k] for k in EVENT_FIELDS])


def history(con, security_id):
    return _rows(con.execute(f'SELECT {EVENT_COLUMNS}, created_at FROM ownership_events '
                             'WHERE security_id=? ORDER BY seq', (security_id,)))


def all_events(con):
    return _rows(con.execute(f'SELECT {EVENT_COLUMNS} FROM ownership_events ORDER BY seq'))


def all_state(con):
    return _rows(con.execute('SELECT security_id, nominal_value, owner, version FROM securities'))


def rehash_from(con, seq):
    """Recompute every hash from `seq` on. Only an operator with DB access can do this -
    used by the 'rewrite' tamper experiments to show the limit of a local hash chain."""
    prev = con.execute('SELECT hash FROM ownership_events WHERE seq < ? ORDER BY seq DESC LIMIT 1', (seq,)).fetchone()
    prev_hash = prev[0] if prev else GENESIS
    for ev in _rows(con.execute(f'SELECT {EVENT_COLUMNS} FROM ownership_events WHERE seq >= ? ORDER BY seq', (seq,))):
        ev['prev_hash'] = prev_hash
        ev['hash'] = event_hash(ev)
        con.execute('UPDATE ownership_events SET prev_hash=?, hash=? WHERE seq=?', (ev['prev_hash'], ev['hash'], ev['seq']))
        prev_hash = ev['hash']
