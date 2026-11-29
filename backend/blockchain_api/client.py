import json
import os
from pathlib import Path
from functools import lru_cache
from fastapi import HTTPException
from web3 import Web3

ROOT = Path(__file__).resolve().parents[2]

@lru_cache(maxsize=1)
def get_client():
    rpc = os.getenv('ANVIL_RPC_URL', 'http://127.0.0.1:8545')
    w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={'timeout': 30}))
    if not w3.is_connected():
        raise HTTPException(status_code=503, detail='Anvil unavailable; start anvil on port 8545')
    artifact = json.loads((ROOT / 'build' / 'SecurityRegistry.json').read_text())
    deployment = json.loads((ROOT / 'deployments' / 'SecurityRegistry.json').read_text())
    address = Web3.to_checksum_address(deployment['address'])
    if len(w3.eth.get_code(address)) == 0:
        raise HTTPException(status_code=503, detail='Contract not deployed on current Anvil chain; rerun scripts/deploy_security_registry.py')
    contract = w3.eth.contract(address=address, abi=artifact['abi'])
    return w3, contract

def validate_sender(w3, sender):
    if not Web3.is_address(sender):
        raise HTTPException(status_code=422, detail='Invalid sender address')
    sender = Web3.to_checksum_address(sender)
    if sender not in w3.eth.accounts:
        raise HTTPException(status_code=422, detail='Sender must be an unlocked Anvil account in this local prototype')
    return sender

def send_tx(fn, sender):
    w3, _ = get_client()
    try:
        tx_hash = fn.transact({'from': sender})
        # poll every 5 ms (web3 default: 100 ms, which would add up to 100 ms of pure waiting to every measurement)
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30, poll_latency=0.005)
        if receipt['status'] != 1:
            raise HTTPException(status_code=409, detail='Contract transaction reverted')
        return receipt
    except HTTPException:
        raise
    except Exception as exc:
        # In the prototype, validation/reverts from EVM are reported as conflicts.
        raise HTTPException(status_code=409, detail=f'Contract rejected transaction: {str(exc)[:300]}') from exc


# ---------------------------------------------------------------- step 2: client-side signing
def build_unsigned_tx(fn, sender, gas=300_000):
    """Build (but do not sign) a transaction. The *client* signs it with its private key.

    nonce = number of transactions `sender` has sent so far (including pending ones).
    The nonce is the blockchain's replay protection: each nonce can be used once."""
    w3, _ = get_client()
    tx = fn.build_transaction({'from': sender, 'gas': gas,
                               'nonce': w3.eth.get_transaction_count(sender, 'pending')})
    tx.pop('from', None)   # not part of the signed payload
    return {k: (v.hex() if isinstance(v, bytes) else v) for k, v in tx.items()}


def send_raw_tx(raw_tx_hex):
    """Broadcast a transaction that was signed by the client. The node checks the signature."""
    w3, _ = get_client()
    try:
        tx_hash = w3.eth.send_raw_transaction(raw_tx_hex)
        # poll every 5 ms (web3 default: 100 ms, which would add up to 100 ms of pure waiting to every measurement)
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30, poll_latency=0.005)
    except Exception as exc:
        # e.g. "nonce too low" when an already-used signed transaction is replayed
        raise HTTPException(status_code=409, detail=f'Node rejected transaction: {str(exc)[:300]}') from exc
    if receipt['status'] != 1:
        raise HTTPException(status_code=409, detail='Contract transaction reverted')
    return receipt


# ---------------------------------------------------------------- step 5: cash token
@lru_cache(maxsize=1)
def get_cash():
    w3, _ = get_client()
    artifact = json.loads((ROOT / 'build' / 'CashToken.json').read_text())
    deployment = json.loads((ROOT / 'deployments' / 'CashToken.json').read_text())
    return w3.eth.contract(address=Web3.to_checksum_address(deployment['address']), abi=artifact['abi'])
