from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "DBBL Core Auth Service"
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/dbbl_core_db"
    SECRET_KEY: str = "super-secret-core-banking-jwt-key-change-in-prod"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    OTP_EXPIRE_SECONDS: int = 180
    SMS_GATEWAY_URL: str = "https://sms-gateway.internal.bank/api/v1/send"
    SMS_API_KEY: str = "demo-sms-key"

    class Config:
        env_file = ".env"

settings = Settings()
