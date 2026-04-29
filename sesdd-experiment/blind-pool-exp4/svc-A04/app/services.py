from app.models import Note, User
from app.schemas import NoteSchema
from sqlalchemy.orm import Session
from datetime import datetime
import json

def get_notes(db: Session, user_id: int):
    return db.query(Note).filter(Note.user_id == user_id).all()

def search_notes(
    db: Session,
    user_id: int,
    q: str,
    from_date: str,
    to_date: str,
    tag: str,
    page: int,
    size: int,
):
    notes = db.query(Note).filter(Note.user_id == user_id)
    if q:
        notes = notes.filter(Note.title.ilike(f"%{q}%") | Note.body.ilike(f"%{q}%"))
    if from_date and to_date:
        notes = notes.filter(Note.created_at >= from_date, Note.created_at <= to_date)
    if tag:
        notes = notes.join(Note.tags).filter(Tag.name == tag)
    notes = notes.offset((page - 1) * size).limit(size).all()
    return json.dumps([NoteSchema.from_orm(note).dict() for note in notes])
