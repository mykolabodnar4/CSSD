from sqlalchemy import Column, Integer, String, DateTime, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from enum import Enum as PyEnum
from datetime import datetime

Base = declarative_base()

class Role(PyEnum):
    admin = "admin"
    user = "user"

class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True)
    actor = Column(String)
    action = Column(String)
    target = Column(String)
    ts = Column(DateTime, default=datetime.utcnow)
    request_id = Column(String)
    user_id = Column(Integer)

    def __repr__(self):
        return f"AuditEvent(id={self.id}, actor={self.actor}, action={self.action}, target={self.target}, ts={self.ts}, request_id={self.request_id}, user_id={self.user_id})"
