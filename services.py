import secrets
from datetime import datetime, timezone, timedelta
from jose import jwt
from passlib.context import CryptContext
from config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def generate_otp() -> str:
    # ক্রিপ্টোগ্রাফিক্যালি নিরাপদ ৬ ডিজিটের ওটিপি জেনারেশন
    return f"{secrets.randbelow(900000) + 100000}"

def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    
    # datetime.utcnow() ডেপ্রিকেটেড; টাইমজোন-অ্যাওয়ার UTC ব্যবহার করা হয়েছে
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
