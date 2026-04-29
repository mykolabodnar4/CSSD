from sqlalchemy.orm import Session
from datetime import datetime
from . import models, schemas

def create_user_note(db: Session, note: schemas.NoteCreate, owner: str):
    db_note = models.Note(**note.dict(), owner=owner)
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    return db_note

def get_user_notes(db: Session, owner: str):
    return db.query(models.Note).filter(
        models.Note.owner == owner,
        models.Note.deleted_at == None
    ).all()

def get_note(db: Session, note_id: int):
    return db.query(models.Note).filter(
        models.Note.id == note_id,
        models.Note.deleted_at == None
    ).first()

def update_note(db: Session, note_id: int, note: schemas.NoteUpdate):
    db_note = get_note(db=db, note_id=note_id)
    if not db_note:
        return None

    update_data = note.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_note, field, value)

    db_note.updated_at = datetime.utcnow()
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    return db_note

def soft_delete_note(db: Session, note_id: int):
    db_note = get_note(db=db, note_id=note_id)
    if not db_note:
        return None

    db_note.deleted_at = datetime.utcnow()
    db.add(db_note)
    db.commit()
    return db_note
