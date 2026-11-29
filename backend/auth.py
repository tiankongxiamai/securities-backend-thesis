"""Signature-based authorization for the two database backends.

Blockchain: the node only accepts a transaction that is signed with the sender's
private key (msg.sender in the contract is derived from that signature).

Databases: we rebuild the same guarantee in application code. The client signs a
text message with the same Ethereum key (EIP-191 "personal_sign"); the backend
recovers the signer's address from the signature and compares it with the owner.

The message contains the security's current `version`. Every successful transfer
increases the version, so an old signature can never be replayed.
"""
from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi import HTTPException

from backend.config import AUTH_MODE


def transfer_message(security_id: str, new_owner: str, version: int) -> str:
    return f'TRANSFER|{security_id}|{new_owner.lower()}|v{version}'


# step 5 (D): delivery-versus-payment needs the consent of BOTH parties
def offer_message(security_id: str, buyer: str, price: int, version: int) -> str:
    return f'OFFER|{security_id}|{buyer.lower()}|{price}|v{version}'


def accept_message(security_id: str, seller: str, price: int, version: int) -> str:
    return f'ACCEPT|{security_id}|{seller.lower()}|{price}|v{version}'


def recover_signer(message: str, signature: str) -> str:
    try:
        return Account.recover_message(encode_defunct(text=message), signature=signature)
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f'Malformed signature: {exc}') from exc


def require_signature(message: str, signature, expected_signer: str):
    """Raise 401/403 unless `signature` over `message` was made by `expected_signer`.

    In AUTH_MODE=none this does nothing (original behaviour)."""
    if AUTH_MODE == 'none':
        return
    if not signature:
        raise HTTPException(status_code=401, detail='Signature required')
    signer = recover_signer(message, signature)
    if signer.lower() != expected_signer.lower():
        raise HTTPException(status_code=403, detail='Signature does not belong to the sender')
