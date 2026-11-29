import sqlite3
from fastapi import HTTPException
from backend.common import validate_owner, validate_id
from .repository import connect, fetch

#Issue：创建一项 Security，并指定初始 Owner 和 Supply。
def issue(payload):
    security_id = validate_id(payload.security_id)
    owner = validate_owner(payload.owner)
    with connect() as con:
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

#Transfer：将现有 Security 的 Ownership 从一个合法 Owner 转移到另一个合法 Owner。
def transfer(security_id, payload):
    security_id = validate_id(security_id)
    sender = validate_owner(payload.sender)
    new_owner = validate_owner(payload.new_owner)
    with connect() as con:
        # Conditional update prevents unauthorized changes even if multiple clients race.
        cursor = con.execute('UPDATE securities SET owner=? WHERE security_id=? AND owner=?', (new_owner, security_id, sender))
        if cursor.rowcount == 0:
            existing = fetch(con, security_id)
            if existing is None:
                raise HTTPException(status_code=404, detail='Security does not exist')
            raise HTTPException(status_code=403, detail='Only current owner can transfer')
        return fetch(con, security_id)
