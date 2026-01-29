from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class AdminRegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str


class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str


class AdminLoginResponse(BaseModel):
    status: bool
    message: str
    token: Optional[str]
    

class AdminProfileResponse(BaseModel):
    id: int
    name: str
    email: str
    photo: Optional[str]
    created_at: Optional[str]
    created_at: datetime   # ✅ FIX HERE

class AdminProfileUpdateRequest(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None