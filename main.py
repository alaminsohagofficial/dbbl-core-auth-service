
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

app = FastAPI(title="DBBL Core Auth Service")

class AuthRequest(BaseModel):
    account_number: str
    pin: str

class OTPRequest(BaseModel):
    account_number: str
    otp: str

@app.get("/")
def read_root():
    return {"status": "Service is running"}

@app.post("/api/v1/auth/login")
def login(auth: AuthRequest):
    # Add your credentials verification logic here
    if auth.account_number == "123456789" and auth.pin == "1234":
        return {"message": "Authentication successful", "status": "OTP_SENT"}
    raise HTTPException(status_code=400, detail="Invalid credentials")

@app.post("/api/v1/auth/verify-otp")
def verify_otp(otp_data: OTPRequest):
    # Add your OTP validation logic here
    if otp_data.otp == "803476":
        return {"message": "Transaction authenticated successfully"}
    raise HTTPException(status_code=400, detail="Invalid or expired OTP")
