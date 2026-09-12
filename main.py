from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from database import engine, Base, get_db
from models import User, OTPRecord
from schemas import UserCreate, LoginRequest, OTPVerifyRequest, TokenResponse
from services import hash_password, verify_password, generate_otp, create_access_token

Base.metadata.create_all(bind=engine)

app = FastAPI(title="DBBL Core Auth Service", version="1.0.0")

@app.post("/api/v1/register", status_code=status.HTTP_201_CREATED)
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter((User.employee_id == user.employee_id) | (User.phone_number == user.phone_number)).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Employee ID or Phone Number already registered")
    
    new_user = User(
        employee_id=user.employee_id,
        phone_number=user.phone_number,
        hashed_password=hash_password(user.password)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User registered successfully", "employee_id": new_user.employee_id}

@app.post("/api/v1/login")
def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.employee_id == credentials.employee_id).first()
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    
    # Generate OTP
    otp_code = generate_otp()
    expires_at = datetime.utcnow() + timedelta(minutes=5)
    
    # Save OTP to database
    otp_record = OTPRecord(phone_number=user.phone_number, otp_code=otp_code, expires_at=expires_at)
    db.add(otp_record)
    db.commit()
    
    # In production, integrate SMS Gateway API here to send `otp_code` to `user.phone_number`
    
    return {
        "message": "OTP sent successfully to registered phone",
        "phone_number": user.phone_number,
        "debug_otp": otp_code  # Remove in pure production environment
    }

@app.post("/api/v1/verify-otp", response_model=TokenResponse)
def verify_otp(payload: OTPVerifyRequest, db: Session = Depends(get_db)):
    otp_record = db.query(OTPRecord).filter(
        OTPRecord.phone_number == payload.phone_number,
        OTPRecord.otp_code == payload.otp_code,
        OTPRecord.is_used == False
    .order_by(OTPRecord.id.desc()).first()
    )
    
    if not otp_record or otp_record.expires_at < datetime.utcnow():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP")
    
    otp_record.is_used = True
    db.commit()
    
    user = db.query(User).filter(User.phone_number == payload.phone_number).first()
    access_token = create_access_token(data={"sub": user.employee_id})
    
    return {"access_token": access_token, "token_type": "bearer"}
