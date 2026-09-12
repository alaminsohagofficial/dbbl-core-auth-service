from pydantic import BaseModel, Field

class UserCreate(BaseModel):
    employee_id: str
    phone_number: str
    password: str

class LoginRequest(BaseModel):
    employee_id: str
    password: str

class OTPVerifyRequest(BaseModel):
    phone_number: str
    otp_code: str = Field(..., min_length=4, max_length=6)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
