from fastapi import FastAPI, Depends, HTTPException, Request, Response
from fastapi.security import HTTPBearer
from pydantic import BaseModel, UUID4
from sqlalchemy.orm import Session
from datetime import datetime
import uuid
import structlog
from secure import SecureHeaders

from .database import get_db
from .models import User, Event
from .auth import get_current_user, validate_jwt
from .schemas import EventOut

secure_headers = SecureHeaders()

app = FastAPI()
logger = structlog.get_logger()

@app.middleware("http")
async def set_secure_headers(request: Request, call_next):
    response = await call_next(request)
    secure_headers.framework.fastapi(response)
    return response

@app.get("/events", response_model=list[EventOut])
async def list_events(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.is_admin:
        events = db.query(Event).order_by(Event.ts.desc()).all()
    else:
        events = db.query(Event).filter(
            Event.actor == current_user.id
        ).order_by(Event.ts.desc()).all()
    
    logger.info(
        "events_listed",
        actor=current_user.id,
        action="list_events",
        target=None,
        timestamp=datetime.utcnow(),
        request_id=request.headers.get("x-request-id")
    )
    return events

@app.get("/events/{event_id}", response_model=EventOut)
async def get_event(
    event_id: UUID4,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Resource not found")
    
    if not current_user.is_admin and event.actor != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    logger.info(
        "event_accessed",
        actor=current_user.id,
        action="get_event",
        target=str(event_id),
        timestamp=datetime.utcnow(),
        request_id=request.headers.get("x-request-id")
    )
    return event
