from sqlalchemy import text
from backend.audit import GENESIS, event_hash
from backend.config import AUDIT_MODE

class DuplicateSecurity(Exception): pass
class MissingSecurity(Exception): pass
class UnauthorizedTransfer(Exception): pass

COLUMNS = 'security_id, nominal_value, owner, version'

def fetch(con, security_id):
    row = con.execute(text(f'SELECT {COLUMNS} FROM securities WHERE security_id=:sid'),
                      {'sid': security_id}).mappings().first()
    return dict(row) if row else None

def insert(con, sid, nominal, owner):
    # ON CONFLICT avoids transaction-aborted state after a duplicate key violation.
    result = con.execute(text("""INSERT INTO securities (security_id,nominal_value,owner)
        VALUES (:sid,:nominal,:owner) ON CONFLICT (security_id) DO NOTHING RETURNING security_id"""),
        {'sid':sid, 'nominal':nominal, 'owner':owner}).first()
    if result is None:
        raise DuplicateSecurity()
    return fetch(con,sid)

def lock(con, sid):
    """Read the row and lock it until COMMIT/ROLLBACK (PostgreSQL row-level lock).

    Before step 2 this lived inside transfer_locked(); it is split out because the
    service now has to check the signature between "lock" and "update"."""
    row = con.execute(text(f'SELECT {COLUMNS} FROM securities WHERE security_id=:sid FOR UPDATE'),
                      {'sid': sid}).mappings().first()
    if row is None:
        raise MissingSecurity()
    return dict(row)

def set_owner(con, sid, new_owner):
    con.execute(text('UPDATE securities SET owner=:owner, version=version+1 WHERE security_id=:sid'),
                {'owner': new_owner, 'sid': sid})


# ---------------------------------------------------------------- step 3: audit history
EVENT_FIELDS = ['seq', 'event_type', 'security_id', 'from_owner', 'to_owner', 'nominal_value', 'price',
                'auth_message', 'signature', 'prev_hash', 'hash']
EVENT_COLUMNS = ', '.join(EVENT_FIELDS)
CHAIN_LOCK_ID = 4242   # any constant; identifies "the hash-chain append lock"

def _rows(result):
    return [dict(r) for r in result.mappings().all()]

def last_event(con):
    rows = _rows(con.execute(text(f'SELECT {EVENT_COLUMNS} FROM ownership_events ORDER BY seq DESC LIMIT 1')))
    return rows[0] if rows else None

def append_event(con, event_type, security_id, from_owner=None, to_owner=None, nominal_value=None,
                 price=None, auth_message=None, signature=None):
    """Append one event in the caller's transaction.

    Unlike SQLite, PostgreSQL lets many transactions write at the same time. For a hash
    chain that is a problem: two transfers could both read the same "last hash" and fork
    the chain. pg_advisory_xact_lock serialises ONLY the append step (until COMMIT) -
    this is the price of a single global hash chain, visible in the concurrency results."""
    if AUDIT_MODE == 'none':
        return
    ev = dict(event_type=event_type, security_id=security_id, from_owner=from_owner, to_owner=to_owner,
              nominal_value=nominal_value, price=price, auth_message=auth_message, signature=signature,
              prev_hash=None, hash=None)
    if AUDIT_MODE == 'hashchain':
        con.execute(text('SELECT pg_advisory_xact_lock(:id)'), {'id': CHAIN_LOCK_ID})
        last = last_event(con)
        ev['seq'] = con.execute(text("SELECT nextval(pg_get_serial_sequence('ownership_events','seq'))")).scalar_one()
        ev['prev_hash'] = last['hash'] if last else GENESIS
        ev['hash'] = event_hash(ev)
        con.execute(text(f'INSERT INTO ownership_events ({EVENT_COLUMNS}) VALUES ('
                         + ', '.join(':' + k for k in EVENT_FIELDS) + ')'), ev)
    else:
        fields = [k for k in EVENT_FIELDS if k != 'seq']
        con.execute(text(f'INSERT INTO ownership_events ({", ".join(fields)}) VALUES ('
                         + ', '.join(':' + k for k in fields) + ')'), ev)

def history(con, sid):
    return _rows(con.execute(text(f'SELECT {EVENT_COLUMNS}, created_at FROM ownership_events '
                                  'WHERE security_id=:sid ORDER BY seq'), {'sid': sid}))

def all_events(con):
    return _rows(con.execute(text(f'SELECT {EVENT_COLUMNS} FROM ownership_events ORDER BY seq')))

def all_state(con):
    return _rows(con.execute(text('SELECT security_id, nominal_value, owner, version FROM securities')))

def rehash_from(con, seq):
    """Operator-only: recompute all hashes from `seq` on (used by the 'rewrite' tamper kinds)."""
    prev = con.execute(text('SELECT hash FROM ownership_events WHERE seq < :s ORDER BY seq DESC LIMIT 1'),
                       {'s': seq}).scalar()
    prev_hash = prev or GENESIS
    for ev in _rows(con.execute(text(f'SELECT {EVENT_COLUMNS} FROM ownership_events WHERE seq >= :s ORDER BY seq'), {'s': seq})):
        ev['prev_hash'] = prev_hash
        ev['hash'] = event_hash(ev)
        con.execute(text('UPDATE ownership_events SET prev_hash=:p, hash=:h WHERE seq=:s'),
                    {'p': ev['prev_hash'], 'h': ev['hash'], 's': ev['seq']})
        prev_hash = ev['hash']
