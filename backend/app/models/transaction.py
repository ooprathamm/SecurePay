from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=True) # Null for TopUp
    receiver_id = Column(Integer, ForeignKey("users.id"))
    amount = Column(Integer) # In cents
    description = Column(String, nullable=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    
    # Cryptographic Chaining
    hash = Column(String, unique=True, nullable=True)
    previous_hash = Column(String, nullable=True)

    sender = relationship("User", foreign_keys=[sender_id], backref="sent_transactions")
    receiver = relationship("User", foreign_keys=[receiver_id], backref="received_transactions")
