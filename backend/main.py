from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator
from database import Base, engine
import models
from routers.notes import router as notes_router

app = FastAPI()
app.include_router(notes_router)
Instrumentator().instrument(app).expose(app)
Base.metadata.create_all(bind=engine)


@app.get("/health")
def health():
    return {"status": "ok"}


