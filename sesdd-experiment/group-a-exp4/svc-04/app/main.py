from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from pydantic import BaseModel
from typing import List
from app.models import Note, User
from app.schemas import NoteSchema, UserSchema
from app.services import get_notes, search_notes
from app.utils import get_db, get_current_user
from fastapi.responses import JSONResponse
from fastapi import status

app = FastAPI()

# OAuth2 Scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Database Connection
SQLALCHEMY_DATABASE_URL = "postgresql://user:password@localhost:5432/database"
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Rate Limiting
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.util import get_remote_address

@app.middleware("http")
async def rate_limit_middleware(request, call_next):
    ip_address = get_remote_address(request)
    if ip_address:
        await FastAPILimiter.limit(ip_address, "60/minute")
    response = await call_next(request)
    return response

# Authentication
@app.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = get_current_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"access_token": user.username, "token_type": "bearer"}

# Search Notes
@app.get("/search")
async def search(
    q: str = "",
    from_date: str = "",
    to_date: str = "",
    tag: str = "",
    page: int = 1,
    size: int = 10,
    db: SessionLocal = Depends(get_db),
    token: str = Depends(oauth2_scheme),
):
    user = get_current_user(token, db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    notes = search_notes(
        db, user.id, q, from_date, to_date, tag, page, size
    )
    return JSONResponse(content=notes, status_code=status.HTTP_200_OK)
