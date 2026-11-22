from fastapi import Depends, FastAPI, Header, HTTPException
from sqlalchemy.orm import Session
from database import Base, engine, get_db
from schemas import FundTransferRequest, LoginRequest, OTPVerifyRequest
from services import (
    execute_realtime_fund_transfer,
    format_deposit_sms,
    initiate_mfa_login,
    verify_otp_and_issue_token,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="DBBL Core Auth & Fund Transfer Service")


@app.post("/auth/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    otp_record = initiate_mfa_login(
        db=db,
        employee_id=req.employee_id,
        phone_number=req.phone_number,
        password=req.password,
    )
    return {
        "message": "OTP sent to registered phone number",
        "employee_id": otp_record.employee_id,
        "expires_at": otp_record.expires_at,
    }


@app.post("/auth/verify-otp")
def verify_otp(req: OTPVerifyRequest, db: Session = Depends(get_db)):
    token = verify_otp_and_issue_token(
        db=db,
        employee_id=req.employee_id,
        otp_code=req.otp_code,
    )
    return {"access_token": token, "token_type": "bearer"}


@app.post("/transfers/realtime")
def realtime_transfer(
    req: FundTransferRequest,
    x_employee_id: str = Header(default="EMP001"),
    db: Session = Depends(get_db),
):
    ledger = execute_realtime_fund_transfer(
        db=db,
        payload=req,
        initiated_by=x_employee_id,
    )
    receiver_net_bal = ledger.receiver.balance
    sms_preview = format_deposit_sms(
        receiver_account=ledger.receiver_account,
        amount=ledger.amount,
        txn_id=ledger.txn_id,
        fee_amount=0.0,
        net_balance=receiver_net_bal,
    )
    return {
        "status": ledger.status,
        "txn_id": ledger.txn_id,
        "sender_account": ledger.sender_account,
        "receiver_account": ledger.receiver_account,
        "amount": str(ledger.amount),
        "receiver_net_balance": str(receiver_net_bal),
        "created_at": ledger.created_at,
        "sms_notification": sms_preview,
    }
    
