from sqlalchemy import text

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
