from sqlalchemy import Column, String, Integer, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.core.database import Base

class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"

    key = Column(String, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    response_status = Column(Integer)
    response_body = Column(String) # JSON string
    created_at = Column(DateTime(timezone=True), server_default=func.now())
