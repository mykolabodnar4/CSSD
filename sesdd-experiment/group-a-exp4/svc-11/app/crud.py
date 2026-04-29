from sqlalchemy.orm import Session
from . import models, schemas
from passlib.context import CryptContext
import hmac
from hashlib import sha256
from .config import settings

pwd_context = CryptContext(schemes=["argon2id"], deprecated="auto")
PEPPER = settings.pepper

def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()

def get_user_by_id(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()

def store_reset_token(db: Session, user_id: int, token: str):
    hashed_token = hmac.new(PEPPER.encode(), token.encode(), sha256).hexdigest()
    db_token = models.ResetToken(user_id=user_id, hashed_token=hashed_token)
    db.add(db_token)
    db.commit()

def invalidate_reset_token(db: Session, token: str):
    hashed_token = hmac.new(PEPPER.encode(), token.encode(), sha256).hexdigest()
    db.query(models.ResetToken).filter(models.ResetToken.hashed_token == hashed_token).delete()
    db.commit()

def update_user_password(db: Session, user_id: int, new_password: str):
    user = get_user_by_id(db, user_id)
    if user:
        user.hashed_password = pwd_context.hash(new_password)
        db.commit()
