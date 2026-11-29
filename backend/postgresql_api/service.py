from fastapi import HTTPException
from backend.common import validate_id, validate_owner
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

def transfer(sid,payload):
    sid=validate_id(sid)
    sender=validate_owner(payload.sender)
    new_owner=validate_owner(payload.new_owner)
    try:
        with engine.begin() as con:
            return repo.transfer_locked(con,sid,sender,new_owner)
    except repo.MissingSecurity as exc:
        raise HTTPException(404,'Security does not exist') from exc
    except repo.UnauthorizedTransfer as exc:
        raise HTTPException(403,'Only current owner can transfer') from exc
