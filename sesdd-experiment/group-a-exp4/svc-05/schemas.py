from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class EventCreate(BaseModel):
    actor: str
    action: str
    target: Optional[str] = None
    request_id: str

class Event(BaseModel):
    id: int
    actor: str
    action: str
    target: Optional[str] = None
    ts: datetime = Field(default_factory=datetime.utcnow)
    request_id: str

    class Config:
        orm_mode = True
