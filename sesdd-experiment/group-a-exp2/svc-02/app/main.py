from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from . import models, schemas, crud
from .database import SessionLocal, engine

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/notes", response_model=schemas.Note, status_code=status.HTTP_201_CREATED)
def create_note(
    note: schemas.NoteCreate,
    current_user: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    return crud.create_user_note(db=db, note=note, owner=current_user)

@app.get("/notes", response_model=List[schemas.Note])
def read_notes(
    current_user: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    return crud.get_user_notes(db=db, owner=current_user)

@app.get("/notes/{note_id}", response_model=schemas.Note)
def read_note(
    note_id: int,
    current_user: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    note = crud.get_note(db=db, note_id=note_id)
    if not note or note.owner != current_user:
        raise HTTPException(status_code=404, detail="Note not found")
    return note

@app.patch("/notes/{note_id}", response_model=schemas.Note)
def update_note(
    note_id: int,
    note: schemas.NoteUpdate,
    current_user: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    db_note = crud.get_note(db=db, note_id=note_id)
    if not db_note or db_note.owner != current_user:
        raise HTTPException(status_code=404, detail="Note not found")
    return crud.update_note(db=db, note_id=note_id, note=note)

@app.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(
    note_id: int,
    current_user: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    db_note = crud.get_note(db=db, note_id=note_id)
    if not db_note or db_note.owner != current_user:
        raise HTTPException(status_code=404, detail="Note not found")
    crud.soft_delete_note(db=db, note_id=note_id)
    return None
