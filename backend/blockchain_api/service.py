from eth_account import Account
from eth_account.typed_transactions import TypedTransaction
from fastapi import HTTPException
from hexbytes import HexBytes
from web3 import Web3
from backend.common import validate_owner, validate_id
from backend.config import AUTH_MODE
from .client import get_client, validate_sender, send_tx, build_unsigned_tx, send_raw_tx

def _format(row):
    return {'security_id': row[0], 'nominal_value': row[1], 'owner': row[2], 'version': None}

def issue(payload):
    w3, contract = get_client()
    security_id = validate_id(payload.security_id)
    owner = validate_owner(payload.owner)
    sender = w3.eth.accounts[0]          # the issuer (deployer) - see onlyIssuer in the contract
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

def prepare_transfer(security_id, sender, new_owner):
    _, contract = get_client()
    fn = contract.functions.transferSecurity(validate_id(security_id), validate_owner(new_owner))
    return {'kind': 'tx', 'tx': build_unsigned_tx(fn, Web3.to_checksum_address(sender))}

def _check_signed_tx(raw_hex, sender, expected_fn):
    """Before broadcasting: the tx must be signed by `sender` and call exactly `expected_fn`."""
    _, contract = get_client()
    try:
        raw = HexBytes(raw_hex)
        signer = Account.recover_transaction(raw)
        decoded = TypedTransaction.from_bytes(raw).as_dict()
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f'Malformed signed transaction: {exc}') from exc
    if signer.lower() != sender.lower():
        raise HTTPException(status_code=403, detail='Transaction is not signed by the sender')
    if (decoded['to'] or b'').hex().lower().removeprefix('0x') != contract.address.lower()[2:] \
            or Web3.to_hex(decoded['data']) != expected_fn._encode_transaction_data():
        raise HTTPException(status_code=409, detail='Signed transaction does not match the request')

def transfer(security_id, payload):
    w3, contract = get_client()
    security_id = validate_id(security_id)
    new_owner = validate_owner(payload.new_owner)
    fn = contract.functions.transferSecurity(security_id, new_owner)
    if AUTH_MODE == 'none':
        # Original prototype: Anvil holds the keys of its test accounts ("unlocked"),
        # so the NODE signs on behalf of whatever `sender` the request names.
        send_tx(fn, validate_sender(w3, payload.sender))
    else:
        if not payload.signature:
            raise HTTPException(status_code=401, detail='Signed transaction required')
        sender = Web3.to_checksum_address(payload.sender)
        _check_signed_tx(payload.signature, sender, fn)
        send_raw_tx(payload.signature)
    return read(security_id)
