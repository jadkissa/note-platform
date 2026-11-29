from pydantic import BaseModel, ConfigDict

class NoteCreate(BaseModel):
    text: str

class NoteRead(NoteCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)