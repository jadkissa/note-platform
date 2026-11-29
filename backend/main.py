from fastapi import FastAPI
from database import Base, engine
import models
from routers.notes import router as notes_router

app = FastAPI()
app.include_router(notes_router)
Base.metadata.create_all(bind=engine)
@app.get("/health")
def health():
    return {"status": "ok"}


