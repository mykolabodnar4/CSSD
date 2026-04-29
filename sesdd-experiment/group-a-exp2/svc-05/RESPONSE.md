I'll implement this audit event microservice with FastAPI, SQLAlchemy, and PostgreSQL. Here are the complete source files:

=== FILE: app/main.py ===
```python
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
```

=== FILE: app/database.py ===
```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

SQLALCHEMY_DATABASE_URL = "postgresql://postgres:postgres@localhost/audit_db"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

=== FILE: app/models.py ===
```python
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
```

=== FILE: app/auth.py ===
```python
from typing import Optional
from pydantic import BaseModel

class User(BaseModel):
    username: str
    is_admin: bool

# In a real application, this would verify JWT tokens or check a database
# For simplicity, we'll use a mock implementation
def get_current_user(token: str) -> User:
    # This is just for demo - in production use proper JWT validation
    if token == "admin_token":
        return User(username="admin", is_admin=True)
    elif token == "user_token":
        return User(username="regular_user", is_admin=False)
    raise ValueError("Invalid token")
```

=== FILE: requirements.txt ===
```text
fastapi==0.95.2
uvicorn==0.22.0
sqlalchemy==2.0.15
psycopg2-binary==2.9.6
pydantic==1.10.7
python-jose==3.3.0
passlib==1.7.4
```

=== FILE: Dockerfile ===
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

=== FILE: docker-compose.yml ===
```yaml
version: '3.8'

services:
  web:
    build: .
    ports:
      - "8000:8000"
    depends_on:
      - db
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db/audit_db

  db:
    image: postgres:13
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
      - POSTGRES_DB=audit_db
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

To run this microservice:

1. Create a `.env` file if you need to customize the database connection
2. Run `docker-compose up`
3. The API will be available at `http://localhost:8000`

Example usage:
- Admin can see all events with token "admin_token"
- Regular user can see only their events with token "user_token"

In a production environment, you would replace the simple token check in `auth.py` with proper JWT validation and user authentication.
