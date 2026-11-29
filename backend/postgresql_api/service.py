from fastapi import HTTPException
from backend.common import validate_id, validate_owner
from backend.auth import transfer_message, require_signature
from .database import engine
from . import repository as repo

def issue(payload):
    sid=validate_id(payload.security_id)
    owner=validate_owner(payload.owner)
    try:
        with engine.begin() as con:
            return repo.insert(con,sid,payload.nominal_value,owner)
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
            row = repo.lock(con, sid)                      # row lock held until COMMIT
            require_signature(transfer_message(sid, new_owner, row['version']), payload.signature, sender)
            if row['owner'].lower() != sender.lower():
                raise repo.UnauthorizedTransfer()
            repo.set_owner(con, sid, new_owner)
            return repo.fetch(con, sid)
    except repo.MissingSecurity as exc:
        raise HTTPException(404,'Security does not exist') from exc
    except repo.UnauthorizedTransfer as exc:
        raise HTTPException(403,'Only current owner can transfer') from exc
