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

class HealthResponse(BaseModel):
    status: str
    system: str
