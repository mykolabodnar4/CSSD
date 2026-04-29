from pydantic import BaseModel, EmailStr

class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    display_name: str | None = None

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    display_name: str | None

    class Config:
        orm_mode = True
