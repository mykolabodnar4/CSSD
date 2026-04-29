from app.models import User
from sqlalchemy.orm import Session

def get_current_user(token: str, db: Session):
    user = db.query(User).filter(User.username == token).first()
    return user

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
