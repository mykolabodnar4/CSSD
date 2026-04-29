from fastapi import FastAPI, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel
from typing import Optional
from . import crud, models, schemas, database
from .config import settings

app = FastAPI()

# Database initialization
database.Base.metadata.create_all(bind=database.engine)

# Password hashing
pwd_context = CryptContext(schemes=["argon2id"], deprecated="auto")

# Token settings
SECRET_KEY = settings.secret_key
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 30

# Dependency to get DB session
def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Token generation and verification
def create_reset_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_reset_token(token: str, db: Session):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise JWTError
        user = crud.get_user_by_id(db, user_id=int(user_id))
        if not user:
            raise JWTError
        return user
    except JWTError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token")

# Pydantic models
class ForgotPasswordRequest(BaseModel):
    email: str

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

# Endpoints
@app.post("/password/forgot", status_code=status.HTTP_202_ACCEPTED)
def forgot_password(request: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = crud.get_user_by_email(db, email=request.email)
    if user:
        reset_token = create_reset_token({"sub": str(user.id)})
        # In a real app, send this token via email
        crud.store_reset_token(db, user_id=user.id, token=reset_token)
    return {"detail": "If the email exists, a reset link has been sent."}

@app.post("/password/reset", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(request: ResetPasswordRequest, db: Session = Depends(get_db)):
    user = verify_reset_token(request.token, db)
    if not pwd_context.verify(request.new_password, user.hashed_password):
        hashed_password = pwd_context.hash(request.new_password)
        crud.update_user_password(db, user_id=user.id, new_password=hashed_password)
        crud.invalidate_reset_token(db, token=request.token)
    return
