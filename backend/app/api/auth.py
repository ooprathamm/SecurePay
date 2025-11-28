from fastapi import APIRouter, Depends, HTTPException, status
from app.api.deps import get_current_user
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from datetime import timedelta
import pyotp

from app.core.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse, Token, TwoFactorSetup, TwoFactorVerify
from app.core.security import get_password_hash, verify_password, create_access_token, encrypt_data, settings
from app.core.audit import create_audit_log

from app.core.limiter import limiter
from fastapi import Request

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

@router.post("/signup", response_model=UserResponse)
@limiter.limit("5/minute")
def signup(request: Request, user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    # Encrypt phone number if provided
    phone_enc = encrypt_data(user.phone_number) if user.phone_number else None
    
    # Generate 2FA secret
    two_fa_secret = pyotp.random_base32()
    
    new_user = User(
        username=user.username,
        email=user.email,
        hashed_password=get_password_hash(user.password),
        phone_number_enc=phone_enc,
        two_factor_secret=two_fa_secret,
        is_two_factor_enabled=False
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    create_audit_log(db, "SIGNUP", f"User {new_user.username} registered", new_user.id, request.client.host)
    return new_user

@router.post("/login", response_model=Token)
@limiter.limit("5/minute")
def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if user.is_two_factor_enabled:
        pass

    create_audit_log(db, "LOGIN", f"User {user.username} logged in", user.id, request.client.host)
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/2fa/setup", response_model=TwoFactorSetup)
def setup_2fa(username: str, db: Session = Depends(get_db)):

    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if not user.two_factor_secret:
         user.two_factor_secret = pyotp.random_base32()
         db.commit()

    uri = pyotp.totp.TOTP(user.two_factor_secret).provisioning_uri(name=user.username, issuer_name=settings.PROJECT_NAME)
    return {"secret": user.two_factor_secret, "uri": uri}

@router.post("/2fa/verify", response_model=bool)
def verify_2fa(username: str, verify: TwoFactorVerify, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    totp = pyotp.TOTP(user.two_factor_secret)
    if totp.verify(verify.token):
        user.is_two_factor_enabled = True
        db.commit()
        return True
    else:
        raise HTTPException(status_code=400, detail="Invalid OTP code")

@router.get("/me", response_model=UserResponse)
def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user
