from fastapi import FastAPI, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel
from typing import Optional
from .database import SessionLocal, engine
from . import models, schemas, crud

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

# Security settings
SECRET_KEY = "your_secret_key"
ALGORITHM = "HS256"
PEPPER = "your_pepper"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Database dependency
def get_db():
    db = SessionLocal()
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
        expire = datetime.utcnow() + timedelta(minutes=30)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY + PEPPER, algorithm=ALGORITHM)

def verify_reset_token(token: str, db: Session):
    try:
        payload = jwt.decode(token, SECRET_KEY + PEPPER, algorithms=[ALGORITHM])
        user_id: int = payload.get("sub")
        if user_id is None:
            raise JWTError
        user = crud.get_user(db, user_id=user_id)
        if user is None:
            raise JWTError
        return user
    except JWTError:
        raise HTTPException(status_code=400, detail="Invalid or expired token")

# Password reset endpoints
@app.post("/password/forgot", status_code=status.HTTP_202_ACCEPTED)
def forgot_password(email: schemas.Email, db: Session = Depends(get_db)):
    user = crud.get_user_by_email(db, email=email.email)
    if user:
        token = create_reset_token({"sub": user.id})
        # Here you would send the token via email
        pass
    return {"detail": "If the email exists, a reset link has been sent."}

@app.post("/password/reset", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(reset_data: schemas.ResetPassword, db: Session = Depends(get_db)):
    user = verify_reset_token(reset_data.token, db)
    if not pwd_context.verify(reset_data.new_password, user.hashed_password):
        hashed_password = pwd_context.hash(reset_data.new_password)
        crud.update_user_password(db, user_id=user.id, hashed_password=hashed_password)
    return
