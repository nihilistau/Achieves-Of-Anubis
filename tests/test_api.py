import pytest
from fastapi.testclient import TestClient
import sys
import os

# Ensure src is in the python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from backend.app import app

client = TestClient(app)

def test_health_check():
    """Verify FastAPI is running and responsive."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"].lower() == "ok"

def test_get_state():
    """Verify the core game state endpoint returns valid JSON."""
    response = client.get("/api/game/state")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "pos" in data
    assert "map_size" in data

def test_admin_logs():
    """Verify the admin log retrieval works."""
    response = client.get("/api/agent/events")
    assert response.status_code == 200
    data = response.json()
    assert "events" in data
    assert isinstance(data["events"], list)
