from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any
class SignupRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    confirm_password: str

from pydantic import BaseModel, EmailStr

class SignupResponse(BaseModel):
    status: bool         # <-- FIXED (was string)
    message: str
    user_id: int


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    status: bool
    message: str
    token: Optional[str] = None
    user: Optional[Dict[str, Any]] = None

class OtpVerifyRequest(BaseModel):
    user_id: int
    otp: str

class ResetPasswordRequest(BaseModel):
    email: str
    otp: str
    new_password: str
    confirm_password: str

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str
    confirm_password: str




class EditProfileRequest(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    contact: Optional[str] = None
    country_code: Optional[str] = None
    location: Optional[str] = None
    address: Optional[str] = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr