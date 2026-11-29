from typing import Optional
from pydantic import BaseModel, Field
# Schema 是 HTTP Data 和 Python Business Logic 之间的数据契约。
# All three backends import these classes, so the HTTP contract is identical.

class IssueRequest(BaseModel):
    security_id: str = Field(min_length=1)
    nominal_value: int = Field(ge=0)
    owner: str

class TransferRequest(BaseModel):
    sender: str
    new_owner: str
    # NEW (step 2). Databases: EIP-191 signature over the prepared message.
    # Blockchain: the complete raw signed transaction (hex). Ignored when AUTH_MODE=none.
    signature: Optional[str] = None

class SecurityResponse(BaseModel):
    security_id: str
    nominal_value: int
    owner: str
    # NEW (step 2). Databases: number of transfers so far (part of the signed message).
    # Blockchain: None (the account nonce plays this role).
    version: Optional[int] = None

class PreparedPayload(BaseModel):
    """What the client has to sign. kind='message' (databases) or kind='tx' (blockchain)."""
    kind: str
    message: Optional[str] = None
    tx: Optional[dict] = None

class TamperRequest(BaseModel):
    """step 3, experiments only. kind: state | history | rewrite_redirect | rewrite_erase (DB)
    or state | rollback (blockchain)."""
    security_id: str
    kind: str
    fake_owner: str = '0x000000000000000000000000000000000000dEaD'

# ---- step 5 (D): delivery-versus-payment
class MintRequest(BaseModel):
    to: str
    amount: int = Field(gt=0)

class OfferRequest(BaseModel):
    sender: str                      # the seller (current owner)
    buyer: str
    price: int = Field(gt=0)
    signature: Optional[str] = None

class AcceptRequest(BaseModel):
    sender: str                      # the buyer
    signature: Optional[str] = None
    # EXPERIMENT ONLY (ENABLE_FAULTS=1): simulate a crash right after the payment leg
    inject_fault: bool = False

class HealthResponse(BaseModel):
    status: str
    system: str
