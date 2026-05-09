import pytest
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "ai-app-compiler"}

def test_compile_empty_prompt():
    response = client.post("/api/v1/compile", json={"prompt": "   "})
    assert response.status_code == 400
    assert "cannot be empty" in response.json()["detail"]
