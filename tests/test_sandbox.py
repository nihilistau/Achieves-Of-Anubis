import sys
import os

# Put src in path before any imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from fastapi.testclient import TestClient
from backend.app import app

client = TestClient(app)

def test_code_run():
    response = client.post(
        "/api/agent/code/run",
        json={"code": "print('Hello from Builder Sandbox')"}
    )
    assert response.status_code == 200
    data = response.json()
    print("Response:", data)
    assert "Hello from Builder Sandbox" in data.get("stdout", "")

if __name__ == "__main__":
    test_code_run()
    print("Test passed!")
