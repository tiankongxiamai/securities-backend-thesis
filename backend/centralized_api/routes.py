from fastapi import APIRouter
from .schemas import IssueRequest, TransferRequest, SecurityResponse
from . import service

router = APIRouter()

@router.get('/health')
def health():
    return {'status': 'ok', 'system': 'centralized'}

#Issue	发行一条新的 Security
@router.post('/securities', response_model=SecurityResponse, status_code=201)
def issue_security(request: IssueRequest):
    return service.issue(request)

@router.get('/securities/{security_id}', response_model=SecurityResponse)
def get_security(security_id: str):
    return service.read(security_id)

#Transfer	将已有 Security 的 Ownership 转移给另一个 Owner
@router.post('/securities/{security_id}/transfer', response_model=SecurityResponse)
def transfer_security(security_id: str, request: TransferRequest):
    return service.transfer(security_id, request)
