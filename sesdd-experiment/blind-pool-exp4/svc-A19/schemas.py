from pydantic import BaseModel
from datetime import datetime

class NoteSchema(BaseModel):
    id: int
    title: str
    body: str
    created_at: datetime
    user_id: int

class SearchRequest(BaseModel):
    q: str
    from_date: datetime
    to_date: datetime
    tag: str
