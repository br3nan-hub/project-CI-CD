import os
os.environ["TESTING"] = "1"

from fastapi.testclient import TestClient
from main.py import app

client = TestClient(app)

def test_docs_endpoint():
    response = client.get("/docs")
    assert response.status_code == 200
