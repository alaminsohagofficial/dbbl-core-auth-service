from pydantic import BaseModel, Field

class UserCreate(BaseModel):
    employee_id: str
    phone_number: str
    password: str

class LoginRequest(BaseModel):
    employee_id: str
    phone_number: str
    pin: str

class OTPVerifyRequest(BaseModel):
    employee_id: str
    otp: str = Field(..., min_length=4, max_length=6)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
