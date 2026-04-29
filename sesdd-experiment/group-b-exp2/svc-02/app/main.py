import os
from datetime import datetime, timedelta
from typing import Annotated

from fastapi import FastAPI, Depends, HTTPException, status, Request, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel, constr, Field
from pydantic_settings import BaseSettings
from sqlalchemy import create_engine, Column, String, Text, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.sql import func
from jwt import PyJWTError
import jwt
from passlib.context import CryptContext
import structlog
from secure import SecureHeaders

# Configuration
class Settings(BaseSettings):
    database_url: str = Field(..., env="DATABASE_URL")
    jwt_secret: str = Field(..., env="JWT_SECRET")
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 480  # 8 hours

settings = Settings()
logger = structlog.get_logger()

# Database setup
Base = declarative_base()
engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Models
class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, index=True)
    hashed_password = Column(String)
    is_active = Column(Boolean, default=True)

class Note(Base):
    __tablename__ = "notes"
    id = Column(String, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    owner_id = Column(String, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
    deleted_at = Column(DateTime, nullable=True)

# Pydantic models
class NoteCreate(BaseModel):
    title: constr(max_length=200)
    body: str = Field(max_length=50000)  # 50KB limit

class NoteUpdate(BaseModel):
    title: constr(max_length=200) | None = None
    body: str | None = Field(max_length=50000, default=None)

class NoteResponse(BaseModel):
    id: str
    title: str
    body: str
    created_at: datetime
    updated_at: datetime

# Security
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
security = HTTPBearer()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def verify_token(token: str) -> str:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return user_id
    except PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    db: Session = Depends(get_db)
):
    token = credentials.credentials
    user_id = verify_token(token)
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    return user_id

# Application setup
app = FastAPI()
app.add_middleware(HTTPSRedirectMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SecureHeaders, hsts=True, hsts_preload=True, hsts_include_subdomains=True)

# Routes
@app.post("/notes", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
async def create_note(
    note: NoteCreate,
    current_user: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    db_note = Note(
        title=note.title,
        body=note.body,
        owner_id=current_user
    )
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    logger.info("Note created", actor=current_user, action="create", target=db_note.id)
    return db_note

@app.get("/notes", response_model=list[NoteResponse])
async def read_notes(
    current_user: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    notes = db.query(Note).filter(
        Note.owner_id == current_user,
        Note.deleted_at == None
    ).all()
    logger.info("Notes retrieved", actor=current_user, action="read_all", target="all_notes")
    return notes

@app.get("/notes/{note_id}", response_model=NoteResponse)
async def read_note(
    note_id: str,
    current_user: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    note = db.query(Note).filter(
        Note.id == note_id,
        Note.owner_id == current_user,
        Note.deleted_at == None
    ).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    logger.info("Note retrieved", actor=current_user, action="read", target=note_id)
    return note

@app.patch("/notes/{note_id}", response_model=NoteResponse)
async def update_note(
    note_id: str,
    note: NoteUpdate,
    current_user: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    db_note = db.query(Note).filter(
        Note.id == note_id,
        Note.owner_id == current_user,
        Note.deleted_at == None
    ).first()
    if not db_note:
        raise HTTPException(status_code=404, detail="Note not found")

    if note.title is not None:
        db_note.title = note.title
    if note.body is not None:
        db_note.body = note.body

    db.commit()
    db.refresh(db_note)
    logger.info("Note updated", actor=current_user, action="update", target=note_id)
    return db_note

@app.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(
    note_id: str,
    current_user: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    note = db.query(Note).filter(
        Note.id == note_id,
        Note.owner_id == current_user,
        Note.deleted_at == None
    ).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    note.deleted_at = datetime.utcnow()
    db.commit()
    logger.info("Note deleted", actor=current_user, action="delete", target=note_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
