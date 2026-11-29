from typing import Optional
from fastapi import APIRouter
from backend.config import modes
from .schemas import IssueRequest, TransferRequest, SecurityResponse, PreparedPayload, TamperRequest
from . import service
from .database import info
router=APIRouter()

@router.get('/health')
def health():
    details=info()
    return {'status':'ok','system':'postgresql', **details, **modes()}

@router.post('/securities',response_model=SecurityResponse,status_code=201)
def issue(payload:IssueRequest):
    return service.issue(payload)

@router.get('/securities/{security_id}',response_model=SecurityResponse)
def read(security_id:str):
    return service.read(security_id)

@router.get('/securities/{security_id}/transfer-payload',response_model=PreparedPayload)
def prepare_transfer(security_id:str, sender:str, new_owner:str):
    return service.prepare_transfer(security_id, sender, new_owner)

@router.post('/securities/{security_id}/transfer',response_model=SecurityResponse)
def transfer(security_id:str,payload:TransferRequest):
    return service.transfer(security_id,payload)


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
