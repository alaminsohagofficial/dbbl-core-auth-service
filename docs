 from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(
    title="DBBL Core Auth Service",
    description="Core Authentication & Dynamic OTP Engine for DBBL Banking Architecture",
    version="1.0.0"
)

class AuthRequest(BaseModel):
    employee_id: str = Field(..., example="EMP10948")
    phone_number: str = Field(..., example="+8801700000000")
    pin: str = Field(..., example="1234")

class OTPVerifyRequest(BaseModel):
    employee_id: str = Field(..., example="EMP10948")
    otp: str = Field(..., example="803476")

@app.get("/", tags=["Health"])
def health_check():
    return {"status": "ONLINE", "service": "DBBL Auth Engine"}

@app.post("/api/v1/auth/login", tags=["Authentication"])
def login(auth: AuthRequest):
    # Credentials validation logic placeholder
    if auth.employee_id == "EMP10948" and auth.pin == "1234":
        return {
            "status": "SUCCESS",
            "message": "Credentials verified. OTP sent to registered phone.",
            "next_step": "VERIFY_OTP"
        }
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid Employee ID or PIN"
    )

@app.post("/api/v1/auth/verify-otp", tags=["Authentication"])
def verify_otp(payload: OTPVerifyRequest):
    # OTP verification logic placeholder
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
