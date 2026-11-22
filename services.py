import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from jose import jwt
from passlib.context import CryptContext
from config import settings
from models import EmployeeUser, OTPRecord, CoreAccount, FundTransferLedger
from schemas import FundTransferRequest

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def generate_otp_code() -> str:
    return str(secrets.randbelow(900000) + 100000)


def send_sms_otp(phone_number: str, otp_code: str) -> bool:
    # Integration hook for Core SMS Gateway
    print(f"[DBBL SMS GATEWAY] Sending OTP {otp_code} to {phone_number}")
    return True


def initiate_mfa_login(
    db: Session, employee_id: str, phone_number: str, password: str
) -> OTPRecord:
    user = (
        db.query(EmployeeUser)
        .filter(
            EmployeeUser.employee_id == employee_id,
            EmployeeUser.phone_number == phone_number,
            EmployeeUser.is_active == True,  # noqa: E712
        )
        .first()
    )

    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Employee ID, Phone Number, or Credentials",
        )

    otp_code = generate_otp_code()
    expires_at = datetime.now(timezone.utc) + timedelta(
        seconds=settings.OTP_EXPIRE_SECONDS
    )

    otp_record = OTPRecord(
        employee_id=user.employee_id,
        otp_code=otp_code,
        expires_at=expires_at,
    )
    db.add(otp_record)
    db.commit()
    db.refresh(otp_record)

    send_sms_otp(user.phone_number, otp_code)
    return otp_record


def verify_otp_and_issue_token(db: Session, employee_id: str, otp_code: str) -> str:
    record = (
        db.query(OTPRecord)
        .filter(
            OTPRecord.employee_id == employee_id,
            OTPRecord.otp_code == otp_code,
            OTPRecord.is_verified == False,  # noqa: E712
        )
        .order_by(OTPRecord.created_at.desc())
        .first()
    )

    if not record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OTP code"
        )

    now_utc = datetime.now(timezone.utc)
    record_expiry = (
        record.expires_at
        if record.expires_at.tzinfo
        else record.expires_at.replace(tzinfo=timezone.utc)
    )

    if now_utc > record_expiry:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="OTP has expired"
        )

    record.is_verified = True
    db.commit()
    db.refresh(record)

    expire = now_utc + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": employee_id, "exp": expire, "scope": "core:banking:transfer"}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def execute_realtime_fund_transfer(
    db: Session, payload: FundTransferRequest, initiated_by: str
) -> FundTransferLedger:
    if payload.sender_account == payload.receiver_account:
        raise HTTPException(
            status_code=400, detail="Sender and receiver accounts must differ"
        )

    if payload.amount <= Decimal("0"):
        raise HTTPException(
            status_code=400, detail="Transfer amount must be greater than zero"
        )

    # Consistent lock ordering by account number to avoid deadlocks
    ordered_accounts = sorted([payload.sender_account, payload.receiver_account])
    locked_accounts: dict[str, CoreAccount] = {}

    for acc_no in ordered_accounts:
        acc = (
            db.query(CoreAccount)
            .filter(CoreAccount.account_number == acc_no)
            .with_for_update()
            .first()
        )
        if not acc:
            raise HTTPException(status_code=404, detail="Core account not found")
        locked_accounts[acc_no] = acc

    sender = locked_accounts[payload.sender_account]
    receiver = locked_accounts[payload.receiver_account]

    if sender.status != "ACTIVE" or receiver.status != "ACTIVE":
        raise HTTPException(
            status_code=403, detail="One or more accounts are inactive"
        )

    sender_balance = Decimal(str(sender.balance))
    receiver_balance = Decimal(str(receiver.balance))

    if sender_balance < payload.amount:
        raise HTTPException(status_code=400, detail="Insufficient account balance")

    sender.balance = sender_balance - payload.amount
    receiver.balance = receiver_balance + payload.amount

    ledger_entry = FundTransferLedger(
        sender_account=sender.account_number,
        receiver_account=receiver.account_number,
        amount=payload.amount,
        channel=payload.channel,
        reference_note=payload.reference_note,
        initiated_by=initiated_by,
        status="SETTLED",
    )
    db.add(ledger_entry)
    db.commit()
    db.refresh(ledger_entry)
    return ledger_entry
