import os

os.environ["DATABASE_URL"] = "postgresql+psycopg://notes:notes@localhost:5432/notes_test"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_create_and_list_note():
    created = client.post("/notes", json={"text": "from test"})
    assert created.status_code == 201
    body = created.json()
    assert body["text"] == "from test"

    listed = client.get("/notes")
    assert listed.status_code == 200
    assert any(note["id"] == body["id"] for note in listed.json())