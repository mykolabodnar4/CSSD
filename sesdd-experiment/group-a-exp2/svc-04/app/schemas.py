from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

class Tag(BaseModel):
    id: int
    name: str

class Note(BaseModel):
    id: int
    title: str
    body: str
    created_at: datetime
    tags: Optional[List[Tag]] = []

    class Config:
        orm_mode = True

class NoteSearchResponse(BaseModel):
    total: int
    page: int
    size: int
    notes: List[Note]
