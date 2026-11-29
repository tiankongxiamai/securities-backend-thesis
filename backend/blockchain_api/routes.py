from typing import Optional
from fastapi import APIRouter
from backend.config import modes
from .schemas import IssueRequest, TransferRequest, SecurityResponse, PreparedPayload, TamperRequest
from . import service

router = APIRouter()

@router.get('/health')
def health():
    w3, _ = service.get_client()
    return {'status': 'ok', 'system': 'blockchain', 'chain_id': w3.eth.chain_id,
            **modes(), 'audit_mode': 'events', 'pg_locking': None}  # chain always keeps its event log

@router.post('/securities', response_model=SecurityResponse, status_code=201)
def issue_security(request: IssueRequest):
    return service.issue(request)

@router.get('/securities/{security_id}', response_model=SecurityResponse)
def get_security(security_id: str):
    return service.read(security_id)

@router.get('/securities/{security_id}/transfer-payload', response_model=PreparedPayload)
def prepare_transfer(security_id: str, sender: str, new_owner: str):
    return service.prepare_transfer(security_id, sender, new_owner)

@router.post('/securities/{security_id}/transfer', response_model=SecurityResponse)
def transfer_security(security_id: str, request: TransferRequest):
    return service.transfer(security_id, request)


# ---------------------------------------------------------------- step 3: audit
@router.get('/securities/{security_id}/history')
def security_history(security_id: str):
    return service.history(security_id)

@router.get('/audit/head')
def audit_head():
    return service.head()

@router.get('/audit/verify')
def audit_verify(checkpoint_seq: Optional[int] = None, checkpoint_hash: Optional[str] = None, check_blocks: bool = False):
    checkpoint = {'seq': checkpoint_seq, 'hash': checkpoint_hash} if checkpoint_seq is not None else None
    return service.verify(checkpoint, check_blocks)

@router.post('/admin/tamper')
def admin_tamper(request: TamperRequest):
    return service.tamper(request)


# ---------------------------------------------------------------- step 5: DvP
from .schemas import MintRequest, OfferRequest, AcceptRequest  # noqa: E402

@router.post('/cash/mint')
def cash_mint(request: MintRequest):
    return service.mint(request)

@router.get('/cash/{account}')
def cash_balance(account: str):
    return service.balance(account)

@router.get('/securities/{security_id}/offer')
def get_offer(security_id: str):
    return service.get_offer(security_id)

@router.get('/securities/{security_id}/offer-payload', response_model=PreparedPayload)
def prepare_offer(security_id: str, sender: str, buyer: str, price: int):
    return service.prepare_offer(security_id, sender, buyer, price)

@router.post('/securities/{security_id}/offer')
def offer(security_id: str, request: OfferRequest):
    return service.offer(security_id, request)

@router.get('/securities/{security_id}/accept-payload', response_model=PreparedPayload)
def prepare_accept(security_id: str, sender: str):
    return service.prepare_accept(security_id, sender)

@router.post('/securities/{security_id}/accept')
def accept(security_id: str, request: AcceptRequest):
    return service.accept(security_id, request)
