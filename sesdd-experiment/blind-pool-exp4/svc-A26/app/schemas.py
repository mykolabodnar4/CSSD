from pydantic import BaseModel, EmailStr, validator
import re

class Email(BaseModel):
    email: EmailStr

class ResetPassword(BaseModel):
    token: str
    new_password: str

    @validator('new_password')
    def validate_password(cls, v):
        if not re.match(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z\d]{8,}$", v):
            raise ValueError("Password must be at least 8 characters long, contain one uppercase letter, one lowercase letter, and one digit.")
        return v
