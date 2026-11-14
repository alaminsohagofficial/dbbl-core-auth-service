from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal
from datetime import datetime

class CredentialVerifyRequest(BaseModel):
    employee_id: str = Field(..., example="EMP-10924")
    phone_number: str = Field(..., example="+8801719732134")
    password: str = Field(..., min_length=6)

class OTPResponse(BaseModel):
    status: str
    message: str
    employee_id: str
    expires_in_seconds: int

class OTPVerifyRequest(BaseModel):
    employee_id: str
    otp_code: str = Field(..., min_length=6, max_length=6)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class FundTransferRequest(BaseModel):
    sender_account: str = Field(..., example="7017511802593")
    receiver_account: str = Field(..., example="1041100034560")
    amount: Decimal = Field(..., gt=0)
    channel: str = Field(default="NEXUSPAY_CORE")
    reference_note: Optional[str] = Field(default="DEAL002905 Settlement")

class FundTransferResponse(BaseModel):
    txn_id: str
    sender_account: str
    receiver_account: str
    amount: Decimal
    channel: str
    status: str
    timestamp: datetime
    
