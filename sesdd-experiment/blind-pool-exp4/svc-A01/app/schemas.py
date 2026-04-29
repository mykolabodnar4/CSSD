from pydantic import BaseModel
from typing import Optional

class UserBase(BaseModel):
    email: str

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    display_name: Optional[str] = None

class User(UserBase):
    id: int
    display_name: Optional[str] = None
    is_active: bool

    class Config:
        orm_mode = True
