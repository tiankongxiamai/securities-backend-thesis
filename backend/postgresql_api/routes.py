from fastapi import APIRouter
from backend.config import modes
from .schemas import IssueRequest, TransferRequest, SecurityResponse, PreparedPayload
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
