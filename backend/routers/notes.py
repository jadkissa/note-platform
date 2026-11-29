from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models import Note
from schemas import NoteCreate, NoteRead

router = APIRouter()

@router.post("/notes", status_code=201, response_model=NoteRead)
def create_note(body: NoteCreate, db: Session = Depends(get_db)):
    note = Note(text=body.text)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note

@router.get("/notes", response_model=list[NoteRead])
def list_notes(db: Session = Depends(get_db)):
    return db.query(Note).order_by(Note.id).all()
