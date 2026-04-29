from sqlalchemy import Column, Integer, String, DateTime
from app.database import Base

class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    actor = Column(String, index=True)
    action = Column(String)
    target = Column(String)
    ts = Column(DateTime)
    request_id = Column(String)
