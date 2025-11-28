from typing import Optional
from pydantic import BaseModel, EmailStr

class UserBase(BaseModel):
    username: str
    email: EmailStr

class UserCreate(UserBase):
    password: str
    phone_number: Optional[str] = None

class UserResponse(UserBase):
    id: int
    is_two_factor_enabled: bool
    # don't return phone_number directly here to show it's "secure", 
    # or return it decrypted if the user requests.
    
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class TwoFactorSetup(BaseModel):
    secret: str
    uri: str

class TwoFactorVerify(BaseModel):
    token: str
