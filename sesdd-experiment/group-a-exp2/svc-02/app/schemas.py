from pydantic import BaseModel, constr
from datetime import datetime
from typing import Optional

class NoteBase(BaseModel):
    title: constr(max_length=200)
    body: str

class NoteCreate(NoteBase):
    pass

class NoteUpdate(BaseModel):
    title: Optional[constr(max_length=200)] = None
    body: Optional[str] = None

class Note(NoteBase):
    id: int
    owner: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    class Config:
        orm_mode = True
