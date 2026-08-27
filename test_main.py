from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ONLINE", "service": "DBBL Auth Engine"}

def test_login_success():
    payload = {
        "employee_id": "EMP10948",
        "phone_number": "+8801700000000",
        "pin": "1234"
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "SUCCESS"

def test_login_failure():
    payload = {
        "employee_id": "WRONG_ID",
        "phone_number": "+8801700000000",
        "pin": "0000"
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401
