from fastapi import APIRouter
from .schemas import IssueRequest, TransferRequest, SecurityResponse
from . import service

router = APIRouter()

@router.get('/health')
def health():
    w3, _ = service.get_client()
    return {'status': 'ok', 'system': 'blockchain', 'chain_id': w3.eth.chain_id}

@router.post('/securities', response_model=SecurityResponse, status_code=201)
def issue_security(request: IssueRequest):
    return service.issue(request)

@router.get('/securities/{security_id}', response_model=SecurityResponse)
def get_security(security_id: str):
    return service.read(security_id)

@router.post('/securities/{security_id}/transfer', response_model=SecurityResponse)
def transfer_security(security_id: str, request: TransferRequest):
    return service.transfer(security_id, request)
