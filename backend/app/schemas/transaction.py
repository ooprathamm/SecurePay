from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class TransactionBase(BaseModel):
    amount: int
    description: Optional[str] = None

class TransferCreate(TransactionBase):
    receiver_username: str

class TopUpCreate(TransactionBase):
    pass

class TransactionResponse(TransactionBase):
    id: int
    sender_username: Optional[str] = None
    receiver_username: str
    timestamp: datetime

    class Config:
        from_attributes = True
