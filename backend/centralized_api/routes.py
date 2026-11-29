from fastapi import APIRouter
from backend.config import modes
from .schemas import IssueRequest, TransferRequest, SecurityResponse, PreparedPayload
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
