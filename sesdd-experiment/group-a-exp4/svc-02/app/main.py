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
    class Config:
        orm_mode = True

# FastAPI app
app = FastAPI()

# Dependency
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
    
    for key, value in note_update.dict().items():
        setattr(note, key, value)
    
    db.commit()
    db.refresh(note)
    return note

@app.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, db: SessionLocal = Depends(get_db), current_user: str = Depends(get_current_user)):
    note = db.query(Note).filter(Note.id == note_id, Note.deleted_at.is_(None)).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    if note.owner.username != current_user:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    note.deleted_at = datetime.utcnow()
    db.commit()
