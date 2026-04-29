from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import AuditEvent
from schemas import AuditEventSchema, UserSchema
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

router = APIRouter()

security = HTTPBearer()

@router.get("/events")
def read_events(db: Session = Depends(get_db), token: HTTPAuthorizationCredentials = Depends(security)):
    user_id, role = authenticate_token(token.credentials)
    if role == "admin":
        return db.query(AuditEvent).all()
    else:
        return db.query(AuditEvent).filter(AuditEvent.user_id == user_id).all()

@router.get("/events/{event_id}")
def read_event(event_id: int, db: Session = Depends(get_db), token: HTTPAuthorizationCredentials = Depends(security)):
    user_id, role = authenticate_token(token.credentials)
    event = db.query(AuditEvent).filter(AuditEvent.id == event_id).first()
    if event:
        if role == "admin" or event.user_id == user_id:
            return event
        else:
            raise HTTPException(status_code=403, detail="Forbidden")
    else:
        raise HTTPException(status_code=404, detail="Event not found")

def authenticate_token(token: str):
    # Replace this with your actual authentication logic
    # For demonstration purposes, assume the token is in the format "user_id:role"
    user_id, role = token.split(":")
    return int(user_id), role
