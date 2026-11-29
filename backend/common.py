from fastapi import HTTPException
from web3 import Web3

ZERO_ADDRESS = '0x0000000000000000000000000000000000000000'

def validate_owner(owner: str) -> str:
    if not Web3.is_address(owner) or int(owner, 16) == 0:
        raise HTTPException(status_code=422, detail='Invalid owner: must be a nonzero Ethereum address')
    return Web3.to_checksum_address(owner)

def validate_id(security_id: str) -> str:
    if not security_id or not security_id.strip():
        raise HTTPException(status_code=422, detail='security_id cannot be empty')
    return security_id
