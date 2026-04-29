from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session

Base = declarative_base()

class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True, index=True)
    actor = Column(String, index=True)
    action = Column(String, index=True)
    target = Column(String, index=True, nullable=True)
    ts = Column(DateTime, index=True, default=datetime.utcnow)
    request_id = Column(String, index=True)

def get_user_by_email(email: str, db: Session):
    # Placeholder for user authentication logic
    # This should be replaced with actual user email verification logic
    if email == "admin@example.com":
        return {"email": email, "role": "admin"}
    elif email.startswith("user"):
        return {"email": email, "role": "user"}
    return None
