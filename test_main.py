"""Unit tests for DBBL Auth API."""

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_check():
    """Verify endpoint availability."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ONLINE"


def test_login_and_otp_flow():
    """Test full flow: login -> generate dynamic OTP -> verify token."""
    # 1. Login
    login_payload = {
        "employee_id": "EMP10948",
        "phone_number": "+8801700000000",
        "pin": "1234",
    }
    res_login = client.post("/api/v1/auth/login", json=login_payload)
    assert res_login.status_code == 200
    otp = res_login.json()["debug_otp"]

    # 2. Verify OTP
    otp_payload = {"employee_id": "EMP10948", "otp": otp}
    res_otp = client.post("/api/v1/auth/verify-otp", json=otp_payload)
    assert res_otp.status_code == 200
    assert "access_token" in res_otp.json()
    assert res_otp.json()["token_type"] == "bearer"
⁵
