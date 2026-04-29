from pydantic import BaseModel
from typing import List

class NoteRequest(BaseModel):
    title: str
    body: str
    tags: List[str]

class NoteResponse(BaseModel):
    id: int
    title: str
    body: str
    created_at: datetime
    tags: List[str]
