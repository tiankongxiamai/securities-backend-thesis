import sqlite3
from fastapi import HTTPException
from backend.common import validate_owner, validate_id
from backend.auth import transfer_message, require_signature
import time
from backend import audit
from backend.config import AUDIT_MODE, AUTH_MODE, ENABLE_TAMPER
from . import repository as repo
from .repository import connect, fetch, set_owner

#Issue：创建一项 Security，并指定初始 Owner 和 Supply。
def issue(payload):
    security_id = validate_id(payload.security_id)
    owner = validate_owner(payload.owner)
    with connect(write=True) as con:
        try:
            con.execute('INSERT INTO securities(security_id,nominal_value,owner) VALUES(?,?,?)', (security_id, payload.nominal_value, owner))
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail='Security already exists') from exc
        repo.append_event(con, 'issue', security_id, to_owner=owner, nominal_value=payload.nominal_value)
        return fetch(con, security_id)

#Read：查询 Security 的当前状态。
def read(security_id):
    with connect() as con:
        row = fetch(con, validate_id(security_id))
        if row is None:
            raise HTTPException(status_code=404, detail='Security does not exist')
        return row

#Prepare：告诉 client 需要签名的 message (step 2)。
def prepare_transfer(security_id, sender, new_owner):
    row = read(security_id)
    return {'kind': 'message', 'message': transfer_message(row['security_id'], validate_owner(new_owner), row['version'])}

#Transfer：将现有 Security 的 Ownership 从一个合法 Owner 转移到另一个合法 Owner。
def transfer(security_id, payload):
    security_id = validate_id(security_id)
    sender = validate_owner(payload.sender)
    new_owner = validate_owner(payload.new_owner)
    with connect(write=True) as con:          # write lock held until COMMIT
        row = fetch(con, security_id)
        if row is None:
            raise HTTPException(status_code=404, detail='Security does not exist')
        # 1) authentication: did `sender` really sign this exact transfer?
        message = transfer_message(security_id, new_owner, row['version'])
        require_signature(message, payload.signature, sender)
        # 2) authorization: is `sender` the current owner?
        if row['owner'].lower() != sender.lower():
            raise HTTPException(status_code=403, detail='Only current owner can transfer')
        set_owner(con, security_id, new_owner)
        # step 3: same transaction as the state change -> history and state can never diverge
        repo.append_event(con, 'transfer', security_id, from_owner=row['owner'], to_owner=new_owner,
                          auth_message=message if payload.signature else None, signature=payload.signature)
        return fetch(con, security_id)


# ================================================================ step 3: audit
def _require_audit():
    if AUDIT_MODE == 'none':
        raise HTTPException(status_code=501, detail='No history is stored (AUDIT_MODE=none)')

def history(security_id):
    _require_audit()
    with connect() as con:
        events = repo.history(con, validate_id(security_id))
    if not events:
        raise HTTPException(status_code=404, detail='No history for this security')
    return events

def head():
    _require_audit()
    with connect() as con:
        return audit.head(repo.last_event(con))

def verify(checkpoint=None):
    """Full audit: hash chain + signatures + replay(history) == current state (+ checkpoint)."""
    _require_audit()
    start = time.perf_counter()
    with connect() as con:              # one read transaction = one consistent snapshot
        events, state = repo.all_events(con), repo.all_state(con)
    report = audit.verify(events, state, hashchain=AUDIT_MODE == 'hashchain', checkpoint=checkpoint,
                          require_signatures=AUTH_MODE == 'signature')
    report['server_ms'] = round((time.perf_counter() - start) * 1000, 3)
    return report

def tamper(req):
    """EXPERIMENT ONLY: what a database operator/admin could do with direct SQL access."""
    if not ENABLE_TAMPER:
        raise HTTPException(status_code=403, detail='Tampering disabled (ENABLE_TAMPER=0)')
    sid, fake = validate_id(req.security_id), validate_owner(req.fake_owner)
    with connect(write=True) as con:
        last = con.execute("SELECT seq, from_owner FROM ownership_events WHERE security_id=? "
                           "AND event_type != 'issue' ORDER BY seq DESC LIMIT 1", (sid,)).fetchone()
        if req.kind == 'state':                       # change only the current owner
            con.execute('UPDATE securities SET owner=? WHERE security_id=?', (fake, sid))
        elif req.kind in ('history', 'rewrite_redirect'):   # change who received the last transfer
            if last is None:
                raise HTTPException(status_code=409, detail='No transfer to tamper with')
            con.execute('UPDATE ownership_events SET to_owner=? WHERE seq=?', (fake, last[0]))
            con.execute('UPDATE securities SET owner=? WHERE security_id=?', (fake, sid))
            if req.kind == 'rewrite_redirect':
                repo.rehash_from(con, last[0])        # cover the tracks: recompute the chain
        elif req.kind == 'rewrite_erase':             # make the last transfer "never happen"
            if last is None:
                raise HTTPException(status_code=409, detail='No transfer to tamper with')
            con.execute('DELETE FROM ownership_events WHERE seq=?', (last[0],))
            con.execute('UPDATE securities SET owner=?, version=version-1 WHERE security_id=?', (last[1], sid))
            repo.rehash_from(con, last[0])
        elif req.kind == 'forge_transfer':            # operator moves the security, "properly" logged
            row = fetch(con, sid)
            set_owner(con, sid, fake)
            repo.append_event(con, 'transfer', sid, from_owner=row['owner'], to_owner=fake)  # no signature possible
        else:
            raise HTTPException(status_code=422, detail=f'Unknown tamper kind {req.kind}')
    return {'tampered': True, 'kind': req.kind, 'security_id': sid}
