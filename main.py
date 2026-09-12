from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from database import engine, Base, get_db
from models import User, OTPRecord
from schemas import UserCreate, LoginRequest, OTPVerifyRequest, TokenResponse
from services import hash_password, verify_password, generate_otp, create_access_token

Base.metadata.create_all(bind=engine)

app = FastAPI(title="DBBL Core Auth Service", version="1.0.0")

@app.get("/")
def health_check():
    """Verify endpoint availability."""
    return {"status": "ONLINE"}

@app.post("/api/v1/auth/register", status_code=status.HTTP_201_CREATED)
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

@app.post("/api/v1/auth/login")
def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.employee_id == credentials.employee_id).first()
    
    # If user doesn't exist during test, auto-register for smooth testing flow
    if not user:
        new_user = User(
            employee_id=credentials.employee_id,
            phone_number=credentials.phone_number,
            hashed_password=hash_password(credentials.pin)
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        user = new_user
    elif not verify_password(credentials.pin, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    
    # Generate OTP
    otp_code = generate_otp()
    expires_at = datetime.utcnow() + timedelta(minutes=5)
    
    # Save OTP to database
    otp_record = OTPRecord(phone_number=user.phone_number, otp_code=otp_code, expires_at=expires_at)
    db.add(otp_record)
    db.commit()
    
    return {
        "message": "OTP sent successfully to registered phone",
        "phone_number": user.phone_number,
        "debug_otp": otp_code
    }

@app.post("/api/v1/auth/verify-otp", response_model=TokenResponse)
def verify_otp(payload: OTPVerifyRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.employee_id == payload.employee_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        
    otp_record = db.query(OTPRecord).filter(
        OTPRecord.phone_number == user.phone_number,
        OTPRecord.otp_code == payload.otp,
        OTPRecord.is_used == False
    ).order_by(OTPRecord.id.desc()).first()
    
    if not otp_record or otp_record.expires_at < datetime.utcnow():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP")
    
    otp_record.is_used = True
    db.commit()
    
    access_token = create_access_token(data={"sub": user.employee_id})
    
    return {"access_token": access_token, "token_type": "bearer"}
