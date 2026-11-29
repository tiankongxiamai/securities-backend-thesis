from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

class DuplicateSecurity(Exception): pass
class MissingSecurity(Exception): pass
class UnauthorizedTransfer(Exception): pass

def fetch(con, security_id):
    row = con.execute(text('SELECT security_id, nominal_value, owner FROM securities WHERE security_id=:sid'),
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

def transfer_locked(con,sid,sender,new_owner):
    # PostgreSQL row-level lock is held until COMMIT/ROLLBACK.
    row = con.execute(text('SELECT owner FROM securities WHERE security_id=:sid FOR UPDATE'),
                      {'sid':sid}).first()
    if row is None:
        raise MissingSecurity()
    if row.owner.lower() != sender.lower():
        raise UnauthorizedTransfer()
    con.execute(text('UPDATE securities SET owner=:owner WHERE security_id=:sid'),
                {'owner':new_owner, 'sid':sid})
    return fetch(con,sid)
