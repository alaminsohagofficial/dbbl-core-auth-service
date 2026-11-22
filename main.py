import logging
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from jose import jwt, JWTError
from config import settings
from database import engine, Base, get_db
from schemas import (
    CredentialVerifyRequest,
    OTPResponse,
    OTPVerifyRequest,
    TokenResponse,
    FundTransferRequest,
    FundTransferResponse,
)
from services import (
    initiate_mfa_login,
    verify_otp_and_issue_token,
    execute_realtime_fund_transfer,
)

logger = logging.getLogger("dbbl_core_auth")

app = FastAPI(
    title="DBBL Core Auth & Real-Time Fund Transfer Service",
    description="Dual-Factor Authentication (MFA), OTP Engine & Core Settlement API",
    version="2.0.0",
)

security = HTTPBearer()


@app.on_event("startup")
def on_startup():
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables verified/created successfully.")
    except SQLAlchemyError as exc:
        logger.error("Database initialization failed during startup: %s", exc)
        raise


def get_current_employee(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> str:
    token = credentials.credentials
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        employee_id: str | None = payload.get("sub")
        if not employee_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload",
            )
        return employee_id
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalid or expired",
        )


@app.get("/health")
def health_check():
    return {"status": "ONLINE", "service": "DBBL Core Auth & Settlement Engine"}


@app.post("/api/v1/auth/verify-credentials", response_model=OTPResponse)
def verify_credentials(req: CredentialVerifyRequest, db: Session = Depends(get_db)):
    otp_record = initiate_mfa_login(
        db, req.employee_id, req.phone_number, req.password
    )
    return OTPResponse(
        status="OTP_SENT",
        message="Dynamic OTP dispatched to registered mobile number",
        employee_id=otp_record.employee_id,
        expires_in_seconds=settings.OTP_EXPIRE_SECONDS,
    )


@app.post("/api/v1/auth/verify-otp", response_model=TokenResponse)
def verify_otp(req: OTPVerifyRequest, db: Session = Depends(get_db)):
    token = verify_otp_and_issue_token(db, req.employee_id, req.otp_code)
    return TokenResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@app.post("/api/v1/core/fund-transfer", response_model=FundTransferResponse)
def realtime_fund_transfer(
    req: FundTransferRequest,
    db: Session = Depends(get_db),
    employee_id: str = Depends(get_current_employee),
):
    txn = execute_realtime_fund_transfer(db, req, initiated_by=employee_id)
    return FundTransferResponse(
        txn_id=txn.txn_id,
        sender_account=txn.sender_account,
        receiver_account=txn.receiver_account,
        amount=txn.amount,
        channel=txn.channel,
        status=txn.status,
        timestamp=txn.created_at,
    )
