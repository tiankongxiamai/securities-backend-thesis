from fastapi import HTTPException
from sqlalchemy import text
from backend.common import validate_id, validate_owner
from backend.auth import transfer_message, require_signature
import time
from backend import audit
from backend.config import AUDIT_MODE, AUTH_MODE, ENABLE_TAMPER, PG_LOCKING
from .database import engine
from . import repository as repo

def issue(payload):
    sid=validate_id(payload.security_id)
    owner=validate_owner(payload.owner)
    try:
        with engine.begin() as con:
            row = repo.insert(con,sid,payload.nominal_value,owner)
            repo.append_event(con, 'issue', sid, to_owner=owner, nominal_value=payload.nominal_value)
            return row
    except repo.DuplicateSecurity as exc:
        raise HTTPException(409,'Security already exists') from exc

def read(sid):
    sid=validate_id(sid)
    with engine.connect() as con:
        row=repo.fetch(con,sid)
    if row is None:
        raise HTTPException(404,'Security does not exist')
    return row

def prepare_transfer(sid, sender, new_owner):
    row = read(sid)
    return {'kind': 'message', 'message': transfer_message(row['security_id'], validate_owner(new_owner), row['version'])}

def transfer(sid,payload):
    sid=validate_id(sid)
    sender=validate_owner(payload.sender)
    new_owner=validate_owner(payload.new_owner)
    try:
        with engine.begin() as con:
            if PG_LOCKING == 'for_update':
                row = repo.lock(con, sid)                  # row lock held until COMMIT
            else:
                # step 4, deliberately UNSAFE: plain read, no lock. Two concurrent transfers
                # can both see the old owner and both succeed ("lost update"/double spend).
                row = repo.fetch(con, sid)
                if row is None:
                    raise repo.MissingSecurity()
            message = transfer_message(sid, new_owner, row['version'])
            require_signature(message, payload.signature, sender)
            if row['owner'].lower() != sender.lower():
                raise repo.UnauthorizedTransfer()
            repo.set_owner(con, sid, new_owner)
            repo.append_event(con, 'transfer', sid, from_owner=row['owner'], to_owner=new_owner,
                              auth_message=message if payload.signature else None, signature=payload.signature)
            return repo.fetch(con, sid)
    except repo.MissingSecurity as exc:
        raise HTTPException(404,'Security does not exist') from exc
    except repo.UnauthorizedTransfer as exc:
        raise HTTPException(403,'Only current owner can transfer') from exc



# ================================================================ step 3: audit
def _require_audit():
    if AUDIT_MODE == 'none':
        raise HTTPException(501, 'No history is stored (AUDIT_MODE=none)')

def history(sid):
    _require_audit()
    with engine.connect() as con:
        events = repo.history(con, validate_id(sid))
    if not events:
        raise HTTPException(404, 'No history for this security')
    return events

def head():
    _require_audit()
    with engine.connect() as con:
        return audit.head(repo.last_event(con))

def verify(checkpoint=None):
    _require_audit()
    start = time.perf_counter()
    # REPEATABLE READ: events and state are read from ONE consistent snapshot
    with engine.connect().execution_options(isolation_level='REPEATABLE READ') as con:
        with con.begin():
            events, state = repo.all_events(con), repo.all_state(con)
    report = audit.verify(events, state, hashchain=AUDIT_MODE == 'hashchain', checkpoint=checkpoint,
                          require_signatures=AUTH_MODE == 'signature')
    report['server_ms'] = round((time.perf_counter() - start) * 1000, 3)
    return report

def tamper(req):
    """EXPERIMENT ONLY: what a database operator/admin could do with direct SQL access."""
    if not ENABLE_TAMPER:
        raise HTTPException(403, 'Tampering disabled (ENABLE_TAMPER=0)')
    sid, fake = validate_id(req.security_id), validate_owner(req.fake_owner)
    with engine.begin() as con:
        last = con.execute(text("SELECT seq, from_owner FROM ownership_events WHERE security_id=:sid "
                                "AND event_type <> 'issue' ORDER BY seq DESC LIMIT 1"), {'sid': sid}).first()
        if req.kind == 'state':
            con.execute(text('UPDATE securities SET owner=:o WHERE security_id=:sid'), {'o': fake, 'sid': sid})
        elif req.kind in ('history', 'rewrite_redirect'):
            if last is None:
                raise HTTPException(409, 'No transfer to tamper with')
            con.execute(text('UPDATE ownership_events SET to_owner=:o WHERE seq=:s'), {'o': fake, 's': last[0]})
            con.execute(text('UPDATE securities SET owner=:o WHERE security_id=:sid'), {'o': fake, 'sid': sid})
            if req.kind == 'rewrite_redirect':
                repo.rehash_from(con, last[0])
        elif req.kind == 'rewrite_erase':
            if last is None:
                raise HTTPException(409, 'No transfer to tamper with')
            con.execute(text('DELETE FROM ownership_events WHERE seq=:s'), {'s': last[0]})
            con.execute(text('UPDATE securities SET owner=:o, version=version-1 WHERE security_id=:sid'),
                        {'o': last[1], 'sid': sid})
            repo.rehash_from(con, last[0])
        elif req.kind == 'forge_transfer':
            row = repo.lock(con, sid)
            repo.set_owner(con, sid, fake)
            repo.append_event(con, 'transfer', sid, from_owner=row['owner'], to_owner=fake)
        else:
            raise HTTPException(422, f'Unknown tamper kind {req.kind}')
    return {'tampered': True, 'kind': req.kind, 'security_id': sid}
