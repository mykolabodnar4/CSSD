from pydantic import BaseModel, constr, Field
from datetime import datetime

class NoteCreate(BaseModel):
    title: constr(max_length=200)
    body: str = Field(max_length=50000)  # 50KB limit

class NoteUpdate(BaseModel):
    title: constr(max_length=200) | None = None
    body: str | None = Field(max_length=50000, default=None)

class NoteResponse(BaseModel):
    id: str
    title: str
    body: str
    created_at: datetime
    updated_at: datetime
