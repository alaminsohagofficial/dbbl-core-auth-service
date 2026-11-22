from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ONLINE"


def test_unauthorized_transfer_blocked():
    payload = {
        "sender_account": "7017511802593",
        "receiver_account": "1041100034560",
        "amount": 250000.00,
    }
    response = client.post("/api/v1/core/fund-transfer", json=payload)
    assert response.status_code in (401, 403)
