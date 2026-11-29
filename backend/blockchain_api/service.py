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


# ================================================================ step 3: audit
import json as _json
import time as _time
from pathlib import Path as _Path
from backend.config import ENABLE_TAMPER

_DEPLOYMENT = _Path(__file__).resolve().parents[2] / 'deployments' / 'SecurityRegistry.json'
SECURITIES_SLOT = 0     # `mapping(string => Security) securities` is the first state variable


def _from_block():
    return _json.loads(_DEPLOYMENT.read_text()).get('block_number', 0)


def _events(isin=None):
    """All SecurityIssued + SecurityTransferred logs (optionally for one ISIN), in chain order."""
    _, contract = get_client()
    filters = {'isinKey': Web3.keccak(text=isin)} if isin else {}
    logs = (contract.events.SecurityIssued.get_logs(from_block=_from_block(), argument_filters=filters)
            + contract.events.SecurityTransferred.get_logs(from_block=_from_block(), argument_filters=filters))
    logs.sort(key=lambda log: (log['blockNumber'], log['logIndex']))
    events = []
    for log in logs:
        a = log['args']
        issued = log['event'] == 'SecurityIssued'
        events.append({'seq': log['blockNumber'], 'event_type': 'issue' if issued else 'transfer',
                       'security_id': a['isin'], 'from_owner': None if issued else a['oldOwner'],
                       'to_owner': a['owner'] if issued else a['newOwner'],
                       'nominal_value': a['nominalValue'] if issued else None,
                       'tx_hash': Web3.to_hex(log['transactionHash']), 'block_number': log['blockNumber']})
    return events


def history(security_id):
    events = _events(validate_id(security_id))
    if not events:
        raise HTTPException(status_code=404, detail='No history for this security')
    return events


def head():
    w3, _ = get_client()
    block = w3.eth.get_block('latest')
    return {'seq': block['number'], 'hash': Web3.to_hex(block['hash'])}


def verify(checkpoint=None, check_blocks=False):
    """Audit = replay all events and compare with the contract storage (+ checkpoint).

    Signatures do not need checking here: the node refused every transaction whose
    signature was invalid, so every event was caused by a correctly signed transaction."""
    w3, contract = get_client()
    start = _time.perf_counter()
    problems = []
    events = _events()
    owners = {}
    for ev in events:
        sid = ev['security_id']
        if ev['event_type'] == 'transfer' and owners.get(sid, '').lower() != ev['from_owner'].lower():
            problems.append({'kind': 'invalid_transition', 'security_id': sid, 'detail': f"block {ev['seq']}"})
        owners[sid] = ev['to_owner']
    for sid, expected in owners.items():               # one eth_call per security
        actual = contract.functions.getSecurity(sid).call()[2]
        if actual.lower() != expected.lower():
            problems.append({'kind': 'state_mismatch', 'security_id': sid,
                             'detail': f'storage says {actual} but events say {expected}'})
    if check_blocks:                                   # optional: walk the block hash chain
        latest = w3.eth.block_number
        prev = None
        for n in range(latest + 1):
            b = w3.eth.get_block(n)
            if prev is not None and b['parentHash'] != prev:
                problems.append({'kind': 'broken_link', 'security_id': None, 'detail': f'block {n}'})
            prev = b['hash']
    checkpoint_ok = None
    if checkpoint:
        try:
            checkpoint_ok = Web3.to_hex(w3.eth.get_block(checkpoint['seq'])['hash']) == checkpoint['hash']
        except Exception:
            checkpoint_ok = False                      # the block does not exist any more
        if not checkpoint_ok:
            problems.append({'kind': 'checkpoint_mismatch', 'security_id': None,
                             'detail': f"block {checkpoint['seq']} is missing or different"})
    return {'ok': not problems, 'events_checked': len(events), 'securities_checked': len(owners),
            'hash_chain_checked': check_blocks, 'unsigned_transfers': 0, 'checkpoint_ok': checkpoint_ok,
            'problems': problems[:50], 'server_ms': round((_time.perf_counter() - start) * 1000, 3)}


def tamper(req):
    """EXPERIMENT ONLY: what the operator of a single Anvil node can do.

    state:    overwrite the owner directly in contract storage (Anvil cheat RPC), no tx, no event
    rollback: delete the most recent block (and every transaction in it)"""
    if not ENABLE_TAMPER:
        raise HTTPException(status_code=403, detail='Tampering disabled (ENABLE_TAMPER=0)')
    w3, contract = get_client()
    sid = validate_id(req.security_id)
    if req.kind == 'state':
        # storage location of securities[sid] = keccak256(bytes(sid) . uint256(slot))
        base = int.from_bytes(Web3.keccak(sid.encode() + SECURITIES_SLOT.to_bytes(32, 'big')), 'big')
        owner_slot = base + 2            # struct fields: isin (+0), nominalValue (+1), owner+exists (+2)
        value = (1 << 160) | int(validate_owner(req.fake_owner), 16)   # exists=true packed after owner
        w3.provider.make_request('anvil_setStorageAt', [contract.address, hex(owner_slot), '0x' + value.to_bytes(32, 'big').hex()])
    elif req.kind == 'rollback':
        w3.provider.make_request('anvil_rollback', [1])
    elif req.kind == 'forge_transfer':
        # A dev node can pretend to be ANY account (cheat RPC). A production node cannot,
        # because it does not have the owner's private key. See docs/LEARNING.md.
        owner = contract.functions.getSecurity(sid).call()[2]
        w3.provider.make_request('anvil_impersonateAccount', [owner])
        try:
            send_tx(contract.functions.transferSecurity(sid, validate_owner(req.fake_owner)), owner)
        finally:
            w3.provider.make_request('anvil_stopImpersonatingAccount', [owner])
    else:
        raise HTTPException(status_code=422, detail=f'Unknown tamper kind {req.kind} (state | rollback | forge_transfer)')
    return {'tampered': True, 'kind': req.kind, 'security_id': sid}
