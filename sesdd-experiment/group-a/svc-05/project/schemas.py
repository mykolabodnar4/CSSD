from pydantic import BaseModel
from typing import Optional

class AuditEventSchema(BaseModel):
    actor: str
    action: str
    target: str
    ts: Optional[datetime]
    request_id: str
    user_id: int

    class Config:
        orm_mode = True

class UserSchema(BaseModel):
    id: int
    role: str

    class Config:
        orm_mode = True
