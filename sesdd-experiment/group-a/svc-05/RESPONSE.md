### Project Structure
The project will be structured as follows:
```markdown
project/
main.py
models.py
schemas.py
routes.py
database.py
requirements.txt
Dockerfile
docker-compose.yml
```

### File Contents

=== FILE: project/main.py ===
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes import events_router
from database import engine, SessionLocal

app = FastAPI()

app.include_router(events_router)

origins = [
    "http://localhost:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"Hello": "World"}
```

=== FILE: project/models.py ===
```python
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
```

=== FILE: project/schemas.py ===
```python
from pydantic import BaseModel
from typing import Optional

class AuditEventSchema(BaseModel):
    actor: str
    action: str
    target: str
    ts: Optional[datetime]
    request_id: str
    user_id: int

    class Config:
        orm_mode = True

class UserSchema(BaseModel):
    id: int
    role: str

    class Config:
        orm_mode = True
```

=== FILE: project/routes.py ===
```python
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
```

=== FILE: project/database.py ===
```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base

SQLALCHEMY_DATABASE_URL = "postgresql://user:password@localhost/dbname"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

=== FILE: project/requirements.txt ===
```
fastapi
uvicorn
sqlalchemy
psycopg2
pydantic
```

=== FILE: project/Dockerfile ===
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

=== FILE: project/docker-compose.yml ===
```yml
version: '3'
services:
  app:
    build: .
    ports:
      - "8000:8000"
    depends_on:
      - db
    environment:
      - DATABASE_URL=postgresql://user:password@db/dbname

  db:
    image: postgres
    environment:
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=password
      - POSTGRES_DB=dbname
    volumes:
      - db-data:/var/lib/postgresql/data

volumes:
  db-data:
```
To run the application, navigate to the project directory and run `docker-compose up --build`. The API will be available at `http://localhost:8000`. You can use a tool like `curl` or a REST client to test the API endpoints.
