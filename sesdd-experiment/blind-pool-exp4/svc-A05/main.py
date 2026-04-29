from fastapi import FastAPI, Depends, HTTPException, Security
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from datetime import datetime
from pydantic import BaseModel, Field
from typing import List, Optional

from database import SessionLocal, engine
from models import Base, Event, get_user_by_email
from schemas import EventCreate, Event

Base.metadata.create_all(bind=engine)

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    user = get_user_by_email(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    return user

@app.get("/events", response_model=List[Event])
def read_events(current_user: dict = Security(get_current_user), db: Session = Depends(get_db)):
    if current_user.get("role") == "admin":
        events = db.query(Event).all()
    else:
        events = db.query(Event).filter(Event.actor == current_user["email"]).all()
    return events

@app.get("/events/{event_id}", response_model=Event)
def get_event(event_id: int, current_user: dict = Security(get_current_user), db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if current_user.get("role") != "admin" and event.actor != current_user["email"]:
        raise HTTPException(status_code=403, detail="Not authorized to view this event")
    return event

@app.post("/events", response_model=Event)
def create_event(event: EventCreate, db: Session = Depends(get_db), current_user: dict = Security(get_current_user)):
    db_event = Event(
        actor=event.actor,
        action=event.action,
        target=event.target,
        ts=event.ts,
        request_id=event.request_id,
    )
    db.add(db_event)
    db.commit()
    db.refresh(db_event)
    return db_event
