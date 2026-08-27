"""DBBL Core Auth Service module."""

import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Dict

import jwt
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

# Security Configuration
SECRET_KEY = os.getenv("JWT_SECRET", "super-secret-dbbl-banking-key-change-in-prod")
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 15

app = FastAPI(
    title="DBBL Core Auth Service",
    description="Core Auth & Dynamic OTP Engine for DBBL System Architecture",
    version="1.0.0",
)

# In-memory store for OTPs (Replace with Redis/DB in production)
otp_storage: Dict[str, dict] = {}


class AuthRequest(BaseModel):
    """Payload model for user credentials."""

    employee_id: str = Field(..., example="EMP10948")
    phone_number: str = Field(..., example="+8801700000000")
    pin: str = Field(..., example="1234")


class OTPVerifyRequest(BaseModel):
    """Payload model for OTP verification."""

    employee_id: str = Field(..., example="EMP10948")
    otp: str = Field(..., example="803476")


def create_access_token(data: dict) -> str:
    """Generate signed JWT access token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


@app.get("/", tags=["Health"])
def health_check():
    """Service health endpoint."""
    return {"status": "ONLINE", "service": "DBBL Auth Engine"}


@app.post("/api/v1/auth/login", tags=["Authentication"])
def login(auth: AuthRequest):
    """Authenticate credentials and dispatch a dynamic 6-digit OTP."""
    # Placeholder credential verification
    if auth.employee_id == "EMP10948" and auth.pin == "1234":
        # Generate dynamic secure 6-digit OTP
        generated_otp = f"{secrets.randbelow(1000000):06d}"

        # Store OTP with a 3-minute expiration limit
        otp_storage[auth.employee_id] = {
            "otp": generated_otp,
            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=3),
        }

        # In production, dispatch `generated_otp` via SMS Gateway here
        return {
            "status": "SUCCESS",
            "message": f"OTP generated and sent to {auth.phone_number[-4:]}",
            "next_step": "VERIFY_OTP",
            "debug_otp": generated_otp,  # Remove debug field in live deployment
        }

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Employee ID or PIN"
    )


@app.post("/api/v1/auth/verify-otp", tags=["Authentication"])
def verify_otp(payload: OTPVerifyRequest):
    """Verify dynamic OTP token and issue JWT."""
    record = otp_storage.get(payload.employee_id)

    if not record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active OTP session found. Please request login again.",
        )

    # Check expiration
    if datetime.now(timezone.utc) > record["expires_at"]:
        del otp_storage[payload.employee_id]
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="OTP has expired"
        )

    # Validate code
    if record["otp"] != payload.otp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OTP code"
        )

    # Clean up OTP after single-use validation
    del otp_storage[payload.employee_id]

    token_payload = {"sub": payload.employee_id, "role": "banking_user"}
    token = create_access_token(token_payload)

    return {"status": "AUTHENTICATED", "access_token": token, "token_type": "bearer"}
