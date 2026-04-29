from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func
from datetime import datetime
from typing import List, Optional
from . import models, schemas, database, rate_limiter

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Dependency to get the database session
def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Dependency to get the current user
def get_current_user(token: str = Depends(oauth2_scheme)):
    # In a real application, decode the token to get the user ID
    # For simplicity, we assume the token is the user ID
    return token

# Rate limiter dependency
def rate_limit(user_id: str = Depends(get_current_user)):
    if not rate_limiter.allow_request(user_id):
        raise HTTPException(status_code=429, detail="Too Many Requests")

@app.get("/search", response_model=schemas.NoteSearchResponse)
def search_notes(
    q: Optional[str] = Query(None),
    from_date: Optional[datetime] = Query(None, alias="from"),
    to_date: Optional[datetime] = Query(None, alias="to"),
    tag: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(10, le=100),
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit)
):
    skip = (page - 1) * size
    query = db.query(models.Note).filter(models.Note.user_id == user_id)

    if q:
        query = query.filter(
            or_(
                models.Note.title.ilike(f"%{q}%"),
                func.to_tsvector("english", models.Note.body).op("@@")(func.to_tsquery("english", q))
            )
        )
    if from_date:
        query = query.filter(models.Note.created_at >= from_date)
    if to_date:
        query = query.filter(models.Note.created_at <= to_date)
    if tag:
        query = query.join(models.NoteTag).join(models.Tag).filter(models.Tag.name == tag)

    total = query.count()
    notes = query.offset(skip).limit(size).all()

    return {
        "total": total,
        "page": page,
        "size": size,
        "notes": [schemas.Note.from_orm(note) for note in notes]
    }
