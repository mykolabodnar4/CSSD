from pydantic import BaseModel
from datetime import datetime
from uuid import UUID

class EventOut(BaseModel):
    id: UUID
    actor: str
    action: str
    target: str | None
    ts: datetime
    request_id: str | None
