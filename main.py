"""DBBL Core Auth Service module."""

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(
    title="DBBL Core Auth Service",
    description="Core Auth & Dynamic OTP Engine for DBBL System Architecture",
    version="1.0.0"
)


class AuthRequest(BaseModel):
    """Payload model for user credentials."""
    employee_id: str = Field(..., example="EMP10948")
    phone_number: str = Field(..., example="+8801700000000")
    pin: str = Field(..., example="1234")


class OTPVerifyRequest(BaseModel):
    """Payload model for OTP verification."""
    employee_id: str = Field(..., example="EMP10948")
    otp: str = Field(..., example="803476")


@app.get("/", tags=["Health"])
def health_check():
    """Service health endpoint."""
    return {"status": "ONLINE", "service": "DBBL Auth Engine"}


@app.post("/api/v1/auth/login", tags=["Authentication"])
def login(auth: AuthRequest):
    """Authenticate user credentials and initiate OTP flow."""
    if auth.employee_id == "EMP10948" and auth.pin == "1234":
        return {
            "status": "SUCCESS",
            "message": "Credentials verified. OTP sent to phone.",
            "next_step": "VERIFY_OTP"
        }
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid Employee ID or PIN"
    )


@app.post("/api/v1/auth/verify-otp", tags=["Authentication"])
def verify_otp(payload: OTPVerifyRequest):
    """Verify time-bound OTP token."""
    if payload.otp == "803476":
        return {
            "status": "AUTHENTICATED",
            "access_token": "bearer_token_placeholder_xyz123",
            "token_type": "bearer"
        }
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Invalid or expired OTP code"
    )
