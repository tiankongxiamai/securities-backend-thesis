from fastapi import APIRouter
from backend.config import modes
from .schemas import IssueRequest, TransferRequest, SecurityResponse, PreparedPayload
from . import service

router = APIRouter()

@router.get('/health')
def health():
    w3, _ = service.get_client()
    return {'status': 'ok', 'system': 'blockchain', 'chain_id': w3.eth.chain_id, **modes()}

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
