from typing import Optional
from fastapi import APIRouter
from backend.config import modes
from .schemas import IssueRequest, TransferRequest, SecurityResponse, PreparedPayload, TamperRequest
from . import service

router = APIRouter()

@router.get('/health')
def health():
    return {'status': 'ok', 'system': 'sqlite', **modes()}

#Issue	发行一条新的 Security
@router.post('/securities', response_model=SecurityResponse, status_code=201)
def issue_security(request: IssueRequest):
    return service.issue(request)

@router.get('/securities/{security_id}', response_model=SecurityResponse)
def get_security(security_id: str):
    return service.read(security_id)

#Prepare (step 2)	返回 client 需要签名的内容
@router.get('/securities/{security_id}/transfer-payload', response_model=PreparedPayload)
def prepare_transfer(security_id: str, sender: str, new_owner: str):
    return service.prepare_transfer(security_id, sender, new_owner)

#Transfer	将已有 Security 的 Ownership 转移给另一个 Owner
@router.post('/securities/{security_id}/transfer', response_model=SecurityResponse)
def transfer_security(security_id: str, request: TransferRequest):
    return service.transfer(security_id, request)


# ---------------------------------------------------------------- step 3: audit
@router.get('/securities/{security_id}/history')
def security_history(security_id: str):
    return service.history(security_id)

@router.get('/audit/head')
def audit_head():
    """The auditor saves this as a checkpoint and later passes it to /audit/verify."""
    return service.head()

@router.get('/audit/verify')
def audit_verify(checkpoint_seq: Optional[int] = None, checkpoint_hash: Optional[str] = None):
    checkpoint = {'seq': checkpoint_seq, 'hash': checkpoint_hash} if checkpoint_seq is not None else None
    return service.verify(checkpoint)

@router.post('/admin/tamper')
def admin_tamper(request: TamperRequest):
    return service.tamper(request)


# ---------------------------------------------------------------- step 5: DvP
from backend import dvp_flow                                   # noqa: E402
from .dvp_store import store                                   # noqa: E402
from .repository import append_event                           # noqa: E402
from .schemas import MintRequest, OfferRequest, AcceptRequest  # noqa: E402

@router.post('/cash/mint')
def cash_mint(request: MintRequest):
    return dvp_flow.mint(store, request)

@router.get('/cash/{account}')
def cash_balance(account: str):
    return dvp_flow.balance(store, account)

@router.get('/securities/{security_id}/offer')
def get_offer(security_id: str):
    return dvp_flow.get_offer(store, security_id)

@router.get('/securities/{security_id}/offer-payload', response_model=PreparedPayload)
def prepare_offer(security_id: str, sender: str, buyer: str, price: int):
    return dvp_flow.prepare_offer(store, security_id, sender, buyer, price)

@router.post('/securities/{security_id}/offer')
def offer(security_id: str, request: OfferRequest):
    return dvp_flow.offer(store, security_id, request)

@router.get('/securities/{security_id}/accept-payload', response_model=PreparedPayload)
def prepare_accept(security_id: str, sender: str):
    return dvp_flow.prepare_accept(store, security_id, sender)

@router.post('/securities/{security_id}/accept')
def accept(security_id: str, request: AcceptRequest):
    return dvp_flow.accept(store, security_id, request, append_event)
