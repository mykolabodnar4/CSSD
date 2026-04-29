from pydantic import BaseModel
from typing import List

class NoteSchema(BaseModel):
    id: int
    title: str
    body: str
    created_at: str
    tags: List[str]

class UserSchema(BaseModel):
    id: int
    username: str
