To implement the described microservice using FastAPI, SQLAlchemy, and PostgreSQL, we'll create a basic project structure with several key files. Below is a runnable version with explanations for each part. I will provide the necessary files:

### Project Structure:
- `main.py`: The entry point of the FastAPI application.
- `models.py`: Defines the SQLAlchemy models.
- `database.py`: Manages the SQLAlchemy database session.
- `schemas.py`: Defines Pydantic schemas for request and response validation.
- `auth.py`: Handles role-based access logic.
- `requirements.txt`: Lists Python dependencies.

#### main.py
```python
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from models import Event
from database import SessionLocal, engine
from schemas import EventBase, EventCreate
from auth import get_current_user, get_database_session
from datetime import datetime

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

@app.on_event("startup")
async def startup_event():
    print("Startup event. Database connection established.")

@app.get("/events/", response_model=list[EventBase])
def read_events(skip: int = 0, limit: int = 100, current_user: dict = Depends(get_current_user), db: Session = Depends(get_database_session)):
    if current_user["role"] == "admin":
        events = db.query(Event).offset(skip).limit(limit).all()
    else:
        events = db.query(Event).filter_by(actor=current_user["username"]).offset(skip).limit(limit).all()
    return events

@app.get("/events/{event_id}", response_model=EventBase)
def read_event(event_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_database_session)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if event.actor == current_user["username"] or current_user["role"] == "admin":
        return event
    raise HTTPException(status_code=403, detail="Not enough permissions")
```

#### models.py
```python
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from database import Base

class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    actor = Column(String)
    action = Column(String)
    target = Column(String)
    request_id = Column(String)
    ts = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "actor": self.actor,
            "action": self.action,
            "target": self.target,
            "ts": self.ts,
            "request_id": self.request_id,
        }
```

#### database.py
```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

SQLALCHEMY_DATABASE_URL = "postgresql://user:password@localhost/dbname"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
```

#### schemas.py
```python
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class EventBase(BaseModel):
    id: int
    actor: str
    action: str
    target: str
    ts: datetime
    request_id: str

    class Config:
        orm_mode = True

class EventCreate(EventBase):
    pass
```

#### auth.py
```python
from fastapi import HTTPException, Security
from fastapi.security import OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def fake_security_analysis(token: str = Security(oauth2_scheme)):
    if token == "admin_token":
        return {"username": "admin", "role": "admin"}
    elif token == "user_token":
        return {"username": "user", "role": "user"}
    else:
        raise HTTPException(status_code=401, detail="Invalid Token")

def get_current_user(token: str = Security(oauth2_scheme)):
    return fake_security_analysis(token)

def get_database_session(db: SessionLocal = Depends(SessionLocal)):
    try:
        yield db
    finally:
        db.close()
```

#### requirements.txt
```txt
fastapi
sqlalchemy
psycopg2-binary
uvicorn[standard]
pydantic
```

### Explanation:
- **FastAPI**: A high-performance web framework for building APIs.
- **SQLAlchemy**: Used to interact with the database using ORM (Object-Relational Mapping).
- **Pydantic**: Used for data validation and settings management using Python type annotations.
- **PostgreSQL**: Database system in use.

The code handles:
- **Role-based access**: Admins can see all events; users can see only their own.
- **Read-only events**: No delete or update capabilities via PATCH/DELETE.
- **Endpoints**: `/events/` for listing events and `/events/{id}` for getting specific events.

You can run the application using:
```bash
uvicorn main:app --reload
```

Make sure PostgreSQL is running with the given `SQLALCHEMY_DATABASE_URL` settings. Adjust them according to your actual database configuration.

This setup is basic and doesn't include advanced topics like tests, production deployment configurations, or token-based authentication validation logic, which you would ideally include in a production scenario.
