import sqlite3
from fastapi import HTTPException
from backend.common import validate_owner, validate_id
from backend.auth import transfer_message, require_signature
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
        require_signature(transfer_message(security_id, new_owner, row['version']), payload.signature, sender)
        # 2) authorization: is `sender` the current owner?
        if row['owner'].lower() != sender.lower():
            raise HTTPException(status_code=403, detail='Only current owner can transfer')
        set_owner(con, security_id, new_owner)
        return fetch(con, security_id)
