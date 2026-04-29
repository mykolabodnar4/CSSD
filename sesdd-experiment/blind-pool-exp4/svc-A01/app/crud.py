from sqlalchemy.orm import Session
from passlib.hash import argon2
from . import models, schemas

def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()

def create_user(db: Session, email: str, hashed_password: str):
    db_user = models.User(email=email, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def authenticate_user(db: Session, email: str, password: str):
    user = get_user_by_email(db, email)
    if not user:
        return False
    if not argon2.verify(password, user.hashed_password):
        return False
    return user

def update_user(db: Session, db_user: models.User, user_update: schemas.UserUpdate):
    if user_update.display_name is not None:
        db_user.display_name = user_update.display_name
    db.commit()
    db.refresh(db_user)
    return db_user
