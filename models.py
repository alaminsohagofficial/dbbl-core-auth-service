from datetime import datetime, timezone
import uuid
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import relationship
from database import Base


class EmployeeUser(Base):
    __tablename__ = "employee_users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    employee_id = Column(String(32), unique=True, index=True, nullable=False)
    phone_number = Column(String(20), unique=True, index=True, nullable=False)
    full_name = Column(String(120), nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class OTPRecord(Base):
    __tablename__ = "otp_records"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    employee_id = Column(
        String(32),
        ForeignKey("employee_users.employee_id"),
        index=True,
        nullable=False,
    )
    otp_code = Column(String(6), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    is_verified = Column(Boolean, default=False)
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class CoreAccount(Base):
    __tablename__ = "core_accounts"

    account_number = Column(String(20), primary_key=True, index=True)
    account_title = Column(String(150), nullable=False)
    branch_name = Column(String(100), nullable=False)
    balance = Column(Numeric(18, 2), default=0.00, nullable=False)
    currency = Column(String(5), default="BDT")
    status = Column(String(20), default="ACTIVE")


class FundTransferLedger(Base):
    __tablename__ = "fund_transfer_ledger"

    txn_id = Column(
        String(36),
        primary_key=True,
        default=lambda: f"FT{uuid.uuid4().hex[:14].upper()}",
    )
    sender_account = Column(
        String(20), ForeignKey("core_accounts.account_number"), nullable=False
    )
    receiver_account = Column(
        String(20), ForeignKey("core_accounts.account_number"), nullable=False
    )
    amount = Column(Numeric(18, 2), nullable=False)
    channel = Column(String(30), default="NEXUSPAY_CORE")
    reference_note = Column(String(200), nullable=True)
    initiated_by = Column(String(32), nullable=False)
    status = Column(String(20), default="SETTLED")
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    sender = relationship(
        "CoreAccount",
        foreign_keys=[sender_account],
        backref="outgoing_transfers",
    )
    receiver = relationship(
        "CoreAccount",
        foreign_keys=[receiver_account],
        backref="incoming_transfers",
    )
