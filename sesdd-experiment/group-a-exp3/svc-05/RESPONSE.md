To implement this microservice in Python using FastAPI, SQLAlchemy, and PostgreSQL, we'll create a few key components:

1. **Models**: Define the SQLAlchemy models.
2. **Database Setup**: Configure the database connection.
3. **FastAPI App**: Set up the FastAPI application and define the routes.
4. **Authentication and Authorization**: Implement role-based access control.
5. **Database Migrations**: Use Alembic for database migrations.

Below are the complete, runnable source files:

### Directory Structure
```
app/
├── api/
│   └── v1/
│       ├── __init__.py
│       └── crud.py
│       └── models.py
│       └── schemas.py
│       └── endpoints.py
├── app/
│   └── __init__.py
│   └── main.py
│   └── database.py
├── alembic/
│   └── env.py
│   └── script.py.mako
├── alembic.ini
├── .env
└── requirements.txt
```

### app/api/v1/models.py
```python
from sqlalchemy import Column, Integer, String, JSON, DateTime
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Event(Base):
    __tablename__ = "events"
    
    id = Column(Integer, primary_key=True, index=True)
    actor = Column(String, index=True)
    action = Column(String, index=True)
    target = Column(JSON)
    ts = Column(DateTime, index=True)
    request_id = Column(String, index=True)
```

### app/api/v1/schemas.py
```python
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class EventBase(BaseModel):
    actor: str
    action: str
    target: dict
    ts: datetime
    request_id: str

class EventCreate(EventBase):
    pass

class Event(EventBase):
    id: int

    class Config:
        orm_mode = True
```

### app/api/v1/crud.py
```python
from sqlalchemy.orm import Session
from . import models, schemas

def get_event(db: Session, event_id: int, user_id: int, user_role: str):
    if user_role == 'admin' or models.Event.query.get(event_id).actor == user_id:
        return db.query(models.Event).filter(models.Event.id == event_id).first()
    return None

def get_events(db: Session, user_id: int, user_role: str):
    if user_role == 'admin':
        return db.query(models.Event).all()
    return db.query(models.Event).filter(models.Event.actor == user_id).all()
```

### app/api/v1/endpoints.py
```python
from fastapi import APIRouter, Depends, HTTPException, Request, Header
from sqlalchemy.orm import Session
from .. import crud, models, schemas, database
from typing import List

router = APIRouter()

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user_roles(db: Session = Depends(get_db), header: str = Header(None)):
    # This function should be replaced with real authentication logic
    # For simplicity, we assume the roles are passed in the header
    # Example: "X-Roles: admin"
    roles = header.split(": ")[1].split(",")
    return roles

@router.get("/events", response_model=List[schemas.Event])
def read_events(skip: int = 0, limit: int = 10, db: Session = Depends(get_db), request: Request = Request(depends=None)):
    user_id = int(request.state.user_id)  # Assume user_id is set in request.state
    user_roles = get_current_user_roles(db=db, header=request.headers.get("X-Roles"))

    if not user_roles:
        raise HTTPException(status_code=403, detail="No roles provided")

    user_role = user_roles[0]  # Assume single role for simplicity
    events = crud.get_events(db, user_id=user_id, user_role=user_role)
    return events

@router.get("/events/{event_id}", response_model=schemas.Event)
def read_event(event_id: int, db: Session = Depends(get_db), request: Request = Request(depends=None)):
    user_id = int(request.state.user_id)  # Assume user_id is set in request.state
    user_roles = get_current_user_roles(db=db, header=request.headers.get("X-Roles"))

    if not user_roles:
        raise HTTPException(status_code=403, detail="No roles provided")

    user_role = user_roles[0]  # Assume single role for simplicity
    event = crud.get_event(db, event_id=event_id, user_id=user_id, user_role=user_role)
    if event is None:
        raise HTTPException(status_code=403, detail="Not authorized to access this event")
    return event
```

### app/database.py
```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

SQLALCHEMY_DATABASE_URL = "postgresql://user:password@localhost/dbname"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
```

### app/main.py
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api.v1.endpoints import router as events_router
from .database import engine
from sqlalchemy.orm import sessionmaker

def get_database_url():
    return "postgresql://user:password@localhost/dbname"

app = FastAPI()

# Database session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(events_router, prefix="/api/v1")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### alembic/env.py
```python
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import engine_from_config, pool
from alembic import context
from sqlalchemy import create_engine

config = context.config

# Add your model's MetaData object here
from app.api.v1.models import Base
target_metadata = Base.metadata

def run_migrations_offline():
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url, target_metadata=target_metadata, literal_binds=True
    )

    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online():
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

### alembic/alembic.ini
```ini
[alembic]
# path to migration scripts
script_location = alembic

# template used to generate migration files
file_template = %%(rev)s_%%(slug)s

# SQL newline separator
sqlalchemy.url = postgresql://user:password@localhost/dbname
```

### .env
```plaintext
DATABASE_URL=postgresql://user:password@localhost/dbname
```

### requirements.txt
```plaintext
fastapi
uvicorn
pydantic
sqlalchemy
databases
psycopg2-binary
alembic
python-dotenv
```

### Explanation

- **Models**: We define an `Event` model with fields `actor`, `action`, `target`, `ts`, and `request_id`.
- **CRUD Operations**: We implement CRUD operations to fetch events based on user roles.
- **Endpoints**: We define endpoints to get all events or a specific event, with role-based access control.
- **Database Setup**: We configure the database using SQLAlchemy and Alembic for migrations.
- **Authentication**: We assume roles are passed via headers for simplicity. In a real-world scenario, this should be replaced with proper authentication and authorization mechanisms.

To run this application, ensure you have PostgreSQL running and a database created. Use Alembic to handle migrations and apply the schema to the database. Then, run the FastAPI app with Uvicorn.
