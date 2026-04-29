Here is the implementation of the microservice:

=== FILE: main.py ===
```python
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from pydantic import BaseModel
from datetime import datetime
from typing import List
from ratelimit import limits, sleep_and_retry

# Database connection
SQLALCHEMY_DATABASE_URL = "postgresql://user:password@host:port/dbname"
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Models
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True)
    password = Column(String)

class Note(Base):
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True)
    title = Column(String)
    body = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(Integer, ForeignKey("users.id"))
    user = relationship("User", backref="notes")
    tags = relationship("Tag", secondary="note_tags", backref="notes")

class Tag(Base):
    __tablename__ = "tags"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True)

class NoteTag(Base):
    __tablename__ = "note_tags"
    note_id = Column(Integer, ForeignKey("notes.id"), primary_key=True)
    tag_id = Column(Integer, ForeignKey("tags.id"), primary_key=True)

# Pydantic models
class NoteRequest(BaseModel):
    title: str
    body: str
    tags: List[str]

class NoteResponse(BaseModel):
    id: int
    title: str
    body: str
    created_at: datetime
    tags: List[str]

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Rate limiting
@sleep_and_retry
@limits(calls=60, period=60)
def rate_limit():
    pass

# FastAPI app
app = FastAPI()

# Dependency to get the current user
async def get_current_user(token: str = Depends(oauth2_scheme)):
    db = SessionLocal()
    user = db.query(User).filter(User.username == token).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user

# Dependency to get the database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Search notes endpoint
@app.get("/search", response_model=List[NoteResponse])
async def search_notes(
    q: str = "",
    from_date: str = "",
    to_date: str = "",
    tag: str = "",
    page: int = 1,
    size: int = 10,
    db: SessionLocal = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rate_limit()
    notes = (
        db.query(Note)
        .filter(Note.user_id == current_user.id)
        .filter(Note.title.ilike(f"%{q}%") if q else True)
        .filter(Note.body.op("@@")(f"to_tsvector('english', {q})") if q else True)
        .filter(Note.created_at >= from_date if from_date else True)
        .filter(Note.created_at <= to_date if to_date else True)
        .filter(Note.tags.any(Tag.name == tag) if tag else True)
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return [NoteResponse(id=note.id, title=note.title, body=note.body, created_at=note.created_at, tags=[tag.name for tag in note.tags]) for note in notes]
```

=== FILE: models.py ===
```python
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True)
    password = Column(String)

class Note(Base):
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True)
    title = Column(String)
    body = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(Integer, ForeignKey("users.id"))
    user = relationship("User", backref="notes")
    tags = relationship("Tag", secondary="note_tags", backref="notes")

class Tag(Base):
    __tablename__ = "tags"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True)

class NoteTag(Base):
    __tablename__ = "note_tags"
    note_id = Column(Integer, ForeignKey("notes.id"), primary_key=True)
    tag_id = Column(Integer, ForeignKey("tags.id"), primary_key=True)
```

=== FILE: schemas.py ===
```python
from pydantic import BaseModel
from typing import List

class NoteRequest(BaseModel):
    title: str
    body: str
    tags: List[str]

class NoteResponse(BaseModel):
    id: int
    title: str
    body: str
    created_at: datetime
    tags: List[str]
```

=== FILE: database.py ===
```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

SQLALCHEMY_DATABASE_URL = "postgresql://user:password@host:port/dbname"
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
```

Note: You'll need to install the required packages using `pip install fastapi sqlalchemy pydantic ratelimit` and create the database tables using `alembic init` and `alembic migrate`. Also, replace the `SQLALCHEMY_DATABASE_URL` with your actual database connection string.
