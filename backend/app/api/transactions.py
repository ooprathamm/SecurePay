from fastapi import APIRouter, Depends, HTTPException, Header
import hashlib
import json
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.user import User
from app.models.transaction import Transaction
from app.models.idempotency import IdempotencyKey
from app.schemas.transaction import TransferCreate, TopUpCreate, TransactionResponse
from app.core.security import settings
from app.api.auth import oauth2_scheme
from jose import jwt, JWTError

from app.api.deps import get_current_user

router = APIRouter()

@router.post("/topup", response_model=TransactionResponse)
def top_up(transaction: TopUpCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if transaction.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    
    current_user.balance += transaction.amount
    
    new_transaction = Transaction(
        sender_id=None, # System topup
        receiver_id=current_user.id,
        amount=transaction.amount,
        description=transaction.description or "Top Up"
    )

    # Cryptographic Chaining
    last_tx = db.query(Transaction).order_by(Transaction.timestamp.desc()).first()
    prev_hash = last_tx.hash if last_tx else "GENESIS_HASH"
    # hash payload for topup
    payload = f"{prev_hash}{new_transaction.receiver_id}{new_transaction.amount}".encode()
    new_transaction.previous_hash = prev_hash
    new_transaction.hash = hashlib.sha256(payload).hexdigest()
    
    db.add(new_transaction)
    db.commit()
    db.refresh(new_transaction)
    
    return TransactionResponse(
        id=new_transaction.id,
        sender_username="System",
        receiver_username=current_user.username,
        amount=new_transaction.amount,
        description=new_transaction.description,
        timestamp=new_transaction.timestamp
    )

@router.post("/transfer", response_model=TransactionResponse)
def transfer(
    transaction: TransferCreate, 
    current_user: User = Depends(get_current_user), 
    db: Session = Depends(get_db),
    idempotency_key: str = Header(None)
):
    # Idempotency Check
    if idempotency_key:
        existing_key = db.query(IdempotencyKey).filter(IdempotencyKey.key == idempotency_key).first()
        if existing_key:
            if existing_key.user_id != current_user.id:
                 raise HTTPException(status_code=403, detail="Idempotency key belongs to another user")
            return json.loads(existing_key.response_body)
    if transaction.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    
    if current_user.balance < transaction.amount:
        raise HTTPException(status_code=400, detail="Insufficient funds")
    
    receiver = db.query(User).filter(User.username == transaction.receiver_username).first()
    if not receiver:
        raise HTTPException(status_code=404, detail="Receiver not found")
    
    if receiver.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot transfer to self")
    
    # Atomic transaction
    current_user.balance -= transaction.amount
    receiver.balance += transaction.amount
    
    new_transaction = Transaction(
        sender_id=current_user.id,
        receiver_id=receiver.id,
        amount=transaction.amount,
        description=transaction.description

    )

    # Cryptographic Chaining
    last_tx = db.query(Transaction).order_by(Transaction.timestamp.desc()).first()
    prev_hash = last_tx.hash if last_tx else "GENESIS_HASH"
    payload = f"{prev_hash}{current_user.id}{receiver.id}{transaction.amount}".encode()
    new_transaction.previous_hash = prev_hash
    new_transaction.hash = hashlib.sha256(payload).hexdigest()
    
    db.add(new_transaction)
    db.commit()
    db.refresh(new_transaction)
    
    response_data = TransactionResponse(
        id=new_transaction.id,
        sender_username=current_user.username,
        receiver_username=receiver.username,
        amount=new_transaction.amount,
        description=new_transaction.description,
        timestamp=new_transaction.timestamp
    )

    # Save Idempotency Key
    if idempotency_key:
        resp_dict = {
            "id": response_data.id,
            "sender_username": response_data.sender_username,
            "receiver_username": response_data.receiver_username,
            "amount": response_data.amount,
            "description": response_data.description,
            "timestamp": response_data.timestamp.isoformat() if response_data.timestamp else None
        }
        
        new_key = IdempotencyKey(
            key=idempotency_key,
            user_id=current_user.id,
            response_status=200,
            response_body=json.dumps(resp_dict)
        )
        db.add(new_key)
        db.commit()

    return response_data

@router.get("/history", response_model=List[TransactionResponse])
def history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    transactions = db.query(Transaction).filter(
        (Transaction.sender_id == current_user.id) | (Transaction.receiver_id == current_user.id)
    ).order_by(Transaction.timestamp.desc()).all()
    
    response = []
    for tx in transactions:
        sender = db.query(User).filter(User.id == tx.sender_id).first() if tx.sender_id else None
        receiver = db.query(User).filter(User.id == tx.receiver_id).first()
        
        response.append(TransactionResponse(
            id=tx.id,
            sender_username=sender.username if sender else "System",
            receiver_username=receiver.username,
            amount=tx.amount,
            description=tx.description,
            timestamp=tx.timestamp
        ))
    
    return response

@router.get("/balance")
def get_balance(current_user: User = Depends(get_current_user)):
    return {"balance": current_user.balance}
