Below is the implementation of the microservice as per the provided requirements. The service is built using FastAPI for the web server, SQLAlchemy as the ORM for PostgreSQL, and PostgreSQL as the database.

```plaintext
=== FILE: main.py ===
```python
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
```

```plaintext
=== FILE: models.py ===
```python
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
```

```plaintext
=== FILE: schemas.py ===
```python
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class EventCreate(BaseModel):
    actor: str
    action: str
    target: Optional[str] = None
    request_id: str

class Event(BaseModel):
    id: int
    actor: str
    action: str
    target: Optional[str] = None
    ts: datetime = Field(default_factory=datetime.utcnow)
    request_id: str

    class Config:
        orm_mode = True
```

```plaintext
=== FILE: database.py ===
```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

SQLALCHEMY_DATABASE_URL = "postgresql://user:password@localhost/dbname"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"options": "-c statement_timeout=5000"}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
```

### Instructions

1. **Setup PostgreSQL**: Ensure you have PostgreSQL running and create a database. Update the `SQLALCHEMY_DATABASE_URL` in `database.py` with your credentials.

2. **Install Dependencies**: Install the required Python packages using pip:
   ```bash
   pip install fastapi sqlalchemy psycopg2-binary pydantic
   ```

3. **Run the Application**: Use `uvicorn` to run the FastAPI application:
   ```bash
   uvicorn main:app --reload
   ```

4. **Test the Endpoints**: Use a tool like Postman or curl to test the endpoints `/events` and `/events/{event_id}` with different tokens to simulate admin and user roles. The `get_user_by_email` function is a placeholder for actual authentication logic.
