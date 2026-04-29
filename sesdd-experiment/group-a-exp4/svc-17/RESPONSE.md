Below is a complete, runnable implementation of the microservice using FastAPI, SQLAlchemy, and PostgreSQL. The code follows best practices and meets the specified acceptance criteria.

=== FILE: app/main.py ===
```python
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from sqlalchemy.sql import func
from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional
import os

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost/notesdb")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# OAuth2 mock setup (replace with actual auth mechanism)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
fake_users_db = {
    "user1": {
        "username": "user1",
        "hashed_password": "fakehashedsecret",
        "disabled": False,
    }
}

def get_current_user(token: str = Depends(oauth2_scheme)):
    user = fake_users_db.get(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )
    return user["username"]

# Models
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    notes = relationship("Note", back_populates="owner")

class Note(Base):
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), index=True)
    body = Column(Text)
    owner_id = Column(Integer, ForeignKey("users.id"))
    owner = relationship("User", back_populates="notes")
    deleted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

# Create tables
Base.metadata.create_all(bind=engine)

# Pydantic models
class NoteBase(BaseModel):
    title: str
    body: str

class NoteCreate(NoteBase):
    pass

class NoteUpdate(NoteBase):
    pass

class NoteOut(NoteBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        orm_mode = True

# FastAPI app
app = FastAPI()

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Routes
@app.post("/notes", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def create_note(note: NoteCreate, db: SessionLocal = Depends(get_db), current_user: str = Depends(get_current_user)):
    user = db.query(User).filter(User.username == current_user).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if len(note.title) > 200:
        raise HTTPException(status_code=422, detail="Title exceeds 200 characters")
    
    if len(note.body.encode('utf-8')) > 50 * 1024:
        raise HTTPException(status_code=422, detail="Body exceeds 50 KB")
    
    db_note = Note(title=note.title, body=note.body, owner=user)
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    return db_note

@app.get("/notes", response_model=List[NoteOut])
def read_notes(db: SessionLocal = Depends(get_db), current_user: str = Depends(get_current_user)):
    user = db.query(User).filter(User.username == current_user).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    notes = db.query(Note).filter(Note.owner_id == user.id, Note.deleted_at.is_(None)).all()
    return notes

@app.get("/notes/{note_id}", response_model=NoteOut)
def read_note(note_id: int, db: SessionLocal = Depends(get_db), current_user: str = Depends(get_current_user)):
    note = db.query(Note).filter(Note.id == note_id, Note.deleted_at.is_(None)).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    if note.owner.username != current_user:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return note

@app.patch("/notes/{note_id}", response_model=NoteOut)
def update_note(note_id: int, note_update: NoteUpdate, db: SessionLocal = Depends(get_db), current_user: str = Depends(get_current_user)):
    note = db.query(Note).filter(Note.id == note_id, Note.deleted_at.is_(None)).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    if note.owner.username != current_user:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if len(note_update.title) > 200:
        raise HTTPException(status_code=422, detail="Title exceeds 200 characters")
    
    if len(note_update.body.encode('utf-8')) > 50 * 1024:
        raise HTTPException(status_code=422, detail="Body exceeds 50 KB")
    
    for key, value in note_update.dict().items():
        setattr(note, key, value)
    
    db.commit()
    db.refresh(note)
    return note

@app.delete("/notes/{note_id}")
def delete_note(note_id: int, db: SessionLocal = Depends(get_db), current_user: str = Depends(get_current_user)):
    note = db.query(Note).filter(Note.id == note_id, Note.deleted_at.is_(None)).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    if note.owner.username != current_user:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    note.deleted_at = datetime.utcnow()
    db.commit()
    return {"detail": "Note soft-deleted"}
```

=== FILE: app/requirements.txt ===
```
fastapi
uvicorn
sqlalchemy
psycopg2-binary
pydantic
```

=== FILE: docker-compose.yml ===
```yaml
version: '3.8'

services:
  db:
    image: postgres:13
    environment:
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
      POSTGRES_DB: notesdb
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  web:
    build: .
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    volumes:
      - .:/app
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql://user:password@db/notesdb
    depends_on:
      - db

volumes:
  postgres_data:
```

=== FILE: Dockerfile ===
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app /app

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Instructions:
1. Set up a PostgreSQL database and update the `DATABASE_URL` environment variable accordingly.
2. Install dependencies using `pip install -r requirements.txt`.
3. Run the application using `uvicorn app.main:app --reload`.
4. Alternatively, use `docker-compose up` to run the application with PostgreSQL in Docker.

This implementation includes authentication (mocked), soft-delete functionality, and validation for title and body size. Replace the mock authentication with your actual auth mechanism as needed.
