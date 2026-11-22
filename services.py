import random
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fastapi import HTTPException, status
from jose import jwt
from passlib.context import CryptContext
import requests
from sqlalchemy.orm import Session
from config import settings
from models import CoreAccount, EmployeeUser, FundTransferLedger, OTPRecord
from schemas import FundTransferRequest

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def generate_otp_code() -> str:
    return str(secrets.randbelow(900000) + 100000)


def generate_txn_id() -> str:
    return str(secrets.randbelow(900000000) + 100000000)


def format_deposit_sms(
    receiver_account: str,
    amount: Decimal,
    txn_id: str,
    fee_amount: Decimal,
    net_balance: Decimal,
) -> str:
    amt_str = str(int(amount)) if amount == amount.to_integral_value() else f"{amount:.2f}"
    return (
        f"Cash Deposit to A/C {receiver_account} with TxnAmount: {amt_str}, "
        f"TxnID: {txn_id}, FeeAmount: {fee_amount:.1f}, NetBal: {net_balance:.2f}."
    )


def send_sms_otp(phone_number: str, otp_code: str) -> bool:
    print(f"[DBBL SMS GATEWAY] Sending OTP {otp_code} to {phone_number}")
    return True


def send_transaction_sms(phone_number: str | None, message: str) -> bool:
    if not phone_number:
        return False

    api_url = getattr(settings, "SMS_API_URL", None)
    api_key = getattr(settings, "SMS_API_KEY", None)
    sender_id = getattr(settings, "SMS_SENDER_ID", "")

    if api_url and api_key:
        try:
            resp = requests.post(
                api_url,
                data={
                    "api_key": api_key,
                    "senderid": sender_id,
                    "number": phone_number,
                    "message": message,
                },
                timeout=10,
            )
            return resp.status_code == 200
        except Exception as exc:
            print(f"[DBBL SMS GATEWAY ERROR] {exc}")
            return False

    print(f"[DBBL SMS GATEWAY] To {phone_number}: {message}")
    return True


def initiate_mfa_login(
    db: Session, employee_id: str, phone_number: str, password: str
) -> OTPRecord:
    user = (
        db.query(EmployeeUser)
        .filter(
            EmployeeUser.employee_id == employee_id.strip(),
            EmployeeUser.phone_number == phone_number.strip(),
            EmployeeUser.is_active.is_(True),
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
            OTPRecord.employee_id == employee_id.strip(),
            OTPRecord.otp_code == otp_code.strip(),
            OTPRecord.is_verified.is_(False),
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

    fee_amount = Decimal("0.0")
    new_sender_balance = sender_balance - payload.amount
    new_receiver_balance = receiver_balance + payload.amount

    sender.balance = new_sender_balance
    receiver.balance = new_receiver_balance

    txn_id = generate_txn_id()
    note_with_txn = (
        f"{payload.reference_note} | TxnID: {txn_id}"
        if payload.reference_note
        else f"TxnID: {txn_id}"
    )

    ledger_entry = FundTransferLedger(
        sender_account=sender.account_number,
        receiver_account=receiver.account_number,
        amount=payload.amount,
        channel=payload.channel,
        reference_note=note_with_txn,
        initiated_by=initiated_by,
        status="SETTLED",
    )
    db.add(ledger_entry)
    db.commit()
    db.refresh(ledger_entry)

    receiver_phone = getattr(receiver, "phone_number", None) or getattr(
        receiver, "mobile_number", None
    )
    sms_msg = format_deposit_sms(
        receiver_account=receiver.account_number,
        amount=payload.amount,
        txn_id=txn_id,
        fee_amount=fee_amount,
        net_balance=new_receiver_balance,
    )
    send_transaction_sms(receiver_phone, sms_msg)

    return ledger_entry
    
