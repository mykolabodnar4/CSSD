from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from sqlalchemy.sql import func
from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

# Database configuration
SQLALCHEMY_DATABASE_URL = "postgresql://user:password@localhost/notes_db"
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# OAuth2 mock setup (replace with actual auth mechanism)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Mock user database (replace with actual user management)
fake_users_db = {
    "user1": {
        "username": "user1",
        "hashed_password": "fakehashedsecret",
        "disabled": False,
    }
}

def get_user(db, username: str):
    if username in db:
        return db[username]

def fake_decode_token(token):
    return get_user(fake_users_db, token)

async def get_current_user(token: str = Depends(oauth2_scheme)):
    user = fake_decode_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )
    return user

# Models
class Note(Base):
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, nullable=False)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    deleted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

Base.metadata.create_all(bind=engine)

# Pydantic models
class NoteCreate(BaseModel):
    title: str
    body: str

class NoteUpdate(BaseModel):
    title: Optional[str] = None
    body: Optional[str] = None

class NoteResponse(BaseModel):
    id: int
    title: str
    body: str
    created_at: datetime
    updated_at: Optional[datetime]

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# FastAPI app
app = FastAPI()

@app.post("/notes", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
def create_note(note: NoteCreate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    if len(note.title) > 200:
        raise HTTPException(status_code=400, detail="Title exceeds 200 characters")
    if len(note.body.encode('utf-8')) > 50 * 1024:
        raise HTTPException(status_code=400, detail="Body exceeds 50 KB")
    
    db_note = Note(user_id=current_user["username"], title=note.title, body=note.body)
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    return db_note

@app.get("/notes", response_model=List[NoteResponse])
def read_notes(db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    return db.query(Note).filter(Note.user_id == current_user["username"], Note.deleted_at == None).all()

@app.get("/notes/{note_id}", response_model=NoteResponse)
def read_note(note_id: int, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    note = db.query(Note).filter(Note.id == note_id, Note.user_id == current_user["username"], Note.deleted_at == None).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return note

@app.patch("/notes/{note_id}", response_model=NoteResponse)
def update_note(note_id: int, note_update: NoteUpdate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    db_note = db.query(Note).filter(Note.id == note_id, Note.user_id == current_user["username"], Note.deleted_at == None).first()
    if not db_note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    if note_update.title and len(note_update.title) > 200:
        raise HTTPException(status_code=400, detail="Title exceeds 200 characters")
    if note_update.body and len(note_update.body.encode('utf-8')) > 50 * 1024:
        raise HTTPException(status_code=400, detail="Body exceeds 50 KB")
    
    for key, value in note_update.dict(exclude_unset=True).items():
        setattr(db_note, key, value)
    db.commit()
    db.refresh(db_note)
    return db_note

@app.delete("/notes/{note_id}")
def delete_note(note_id: int, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    db_note = db.query(Note).filter(Note.id == note_id, Note.user_id == current_user["username"], Note.deleted_at == None).first()
    if not db_note:
        raise HTTPException(status_code=404, detail="Note not found")
    db_note.deleted_at = datetime.utcnow()
    db.commit()
    return {"detail": "Note deleted"}
