from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "Secure Fintech App"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "SECURE_SECRET_KEY"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    

    DATABASE_URL: str = "sqlite:///./sql_app.db"
    

    ENCRYPTION_KEY: str = "32_BYTE_KEY_FOR_AES"

    class Config:
        env_file = ".env"

settings = Settings()
