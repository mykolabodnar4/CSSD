from sqlalchemy.orm import Session
from . import models, schemas

def get_user(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()

def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()

def update_user_password(db: Session, user_id: int, hashed_password: str):
    db.query(models.User).filter(models.User.id == user_id).update({models.User.hashed_password: hashed_password})
    db.commit()
