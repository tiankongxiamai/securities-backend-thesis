from pydantic import BaseModel, Field
# Schema 是 HTTP Data 和 Python Business Logic 之间的数据契约。

class IssueRequest(BaseModel):
    security_id: str = Field(min_length=1)
    nominal_value: int = Field(ge=0)
    owner: str

class TransferRequest(BaseModel):
    sender: str
    new_owner: str

class SecurityResponse(BaseModel):
    security_id: str
    nominal_value: int
    owner: str

class HealthResponse(BaseModel):
    status: str
    system: str
