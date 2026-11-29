from fastapi import HTTPException
from backend.common import validate_owner, validate_id
from .client import get_client, validate_sender, send_tx

def _format(row):
    return {'security_id': row[0], 'nominal_value': row[1], 'owner': row[2]}

def issue(payload):
    w3, contract = get_client()
    security_id = validate_id(payload.security_id)
    owner = validate_owner(payload.owner)
    sender = w3.eth.accounts[0]
    send_tx(contract.functions.issueSecurity(security_id, payload.nominal_value, owner), sender)
    return read(security_id)

def read(security_id):
    _, contract = get_client()
    try:
        return _format(contract.functions.getSecurity(validate_id(security_id)).call())
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f'Security does not exist: {str(exc)[:200]}') from exc

def transfer(security_id, payload):
    w3, contract = get_client()
    security_id = validate_id(security_id)
    sender = validate_sender(w3, payload.sender)
    new_owner = validate_owner(payload.new_owner)
    send_tx(contract.functions.transferSecurity(security_id, new_owner), sender)
    return read(security_id)
