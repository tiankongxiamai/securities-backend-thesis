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
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30)
        if receipt['status'] != 1:
            raise HTTPException(status_code=409, detail='Contract transaction reverted')
        return receipt
    except HTTPException:
        raise
    except Exception as exc:
        # In the prototype, validation/reverts from EVM are reported as conflicts.
        raise HTTPException(status_code=409, detail=f'Contract rejected transaction: {str(exc)[:300]}') from exc
