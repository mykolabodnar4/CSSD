from fastapi import FastAPI, Depends, HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional
from app.database import SessionLocal, engine, get_db
from app.models import Base, Event
from app.auth import get_current_user, User

app = FastAPI()
security = HTTPBearer()

Base.metadata.create_all(bind=engine)

class EventCreate(BaseModel):
    action: str
    target: str
    request_id: str

class EventResponse(EventCreate):
    id: int
    actor: str
    ts: datetime

    class Config:
        orm_mode = True

@app.post("/events/", response_model=EventResponse)
async def create_event(
    event: EventCreate,
    credentials: HTTPAuthorizationCredentials = Security(security),
    db: SessionLocal = Depends(get_db)
):
    current_user = get_current_user(credentials.credentials)
    db_event = Event(
        actor=current_user.username,
        action=event.action,
        target=event.target,
        request_id=event.request_id,
        ts=datetime.utcnow()
    )
    db.add(db_event)
    db.commit()
    db.refresh(db_event)
    return db_event

@app.get("/events/", response_model=List[EventResponse])
async def read_events(
    credentials: HTTPAuthorizationCredentials = Security(security),
    db: SessionLocal = Depends(get_db)
):
    current_user = get_current_user(credentials.credentials)
    if current_user.is_admin:
        return db.query(Event).order_by(Event.ts.desc()).all()
    return db.query(Event).filter(Event.actor == current_user.username).order_by(Event.ts.desc()).all()

@app.get("/events/{event_id}", response_model=EventResponse)
async def read_event(
    event_id: int,
    credentials: HTTPAuthorizationCredentials = Security(security),
    db: SessionLocal = Depends(get_db)
):
    current_user = get_current_user(credentials.credentials)
    db_event = db.query(Event).filter(Event.id == event_id).first()
    if not db_event:
        raise HTTPException(status_code=404, detail="Event not found")
    if not current_user.is_admin and db_event.actor != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to view this event")
    return db_event
