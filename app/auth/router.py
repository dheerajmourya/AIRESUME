from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from jose import jwt
from datetime import datetime, timedelta
from pydantic import BaseModel

from app.database import get_db
from app.models.user import User
from app.auth.schemas import ChangePasswordRequest,ForgotPasswordRequest,EditProfileRequest, SignupRequest, LoginRequest, LoginResponse, OtpVerifyRequest,ResetPasswordRequest
from app.config import settings
from app.utils import generate_otp
from app.services.email_service import send_otp_email
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import Header, HTTPException


security = HTTPBearer()
router = APIRouter(tags=["Auth"])



def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    token = credentials.credentials  # "Bearer xxx" se sirf token part

    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGO])
        user_id = int(payload["sub"])
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user


# Password Hashing
pwd_context = CryptContext(
    schemes=["argon2","bcrypt"],
    deprecated="auto"
)

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

# JWT Creation
def create_token(user_id: int):
    expire = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRY)
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGO)


# ==================================================================
# SIGNUP with OTP + EXPIRY + last_otp_sent_time
# ==================================================================
@router.post("/signup")
def signup(data: SignupRequest, db: Session = Depends(get_db)):

    if data.password != data.confirm_password:
        return {"status": False, "message": "Passwords do not match"}

    existing = db.query(User).filter(User.email == data.email.lower()).first()
    if existing:
        return {"status": False, "message": "Email already registered"}

    otp = generate_otp()
    expiry = datetime.utcnow() + timedelta(minutes=5)

    user = User(
        name=data.name.strip(),
        email=data.email.lower(),
        password=hash_password(data.password),
        otp=otp,
        otp_expiry=expiry,
        last_otp_sent_time=datetime.utcnow(),
        otp_attempts=0,
        is_verified=False,
        is_blocked=False
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    send_otp_email(user.email, otp)

    return {
        "status": True,
        "message": "Signup successful. OTP sent to your email.",
        "user_id": user.id
    }


# ==================================================================
# VERIFY OTP with expiry + attempt limit + block system
# ==================================================================
# ==================================================================
# VERIFY OTP with expiry + attempt limit + block system
# ==================================================================
@router.post("/verify-otp")
def verify_otp(data: OtpVerifyRequest, db: Session = Depends(get_db)):

    user = db.query(User).filter(User.id == data.user_id).first()

    if not user:
        return {"status": False, "message": "User not found"}

    # Account Blocked?
    if user.is_blocked:
        return {"status": False, "message": "Account blocked due to too many wrong OTP attempts."}

    # OTP Expired?
    if user.otp_expiry and user.otp_expiry < datetime.utcnow():
        return {"status": False, "message": "OTP expired. Please request a new one."}

    # WRONG OTP (safe compare using string)
    if str(user.otp) != str(data.otp):
        user.otp_attempts += 1

        # Block after 3 wrong attempts
        if user.otp_attempts >= 3:
            user.is_blocked = True
            db.commit()
            return {"status": False, "message": "Too many wrong attempts. Account blocked."}

        db.commit()
        remaining = 3 - user.otp_attempts
        return {
            "status": False,
            "message": f"Invalid OTP. {remaining} attempts remaining."
        }

    # CORRECT OTP
    user.is_verified = True
    user.otp = None
    user.otp_expiry = None
    user.otp_attempts = 0
    user.is_blocked = False
    db.commit()

    return {"status": True, "message": "Email verified successfully"}

# ==================================================================
# RESEND OTP (1-MINUTE COOL DOWN)
# ==================================================================
@router.post("/resend-otp")
def resend_otp(user_id: int, db: Session = Depends(get_db)):

    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        return {"status": False, "message": "User not found"}

    if user.is_verified:
        return {"status": False, "message": "User already verified"}

    # Cooldown check (1 minute)
    if user.last_otp_sent_time:
        time_passed = datetime.utcnow() - user.last_otp_sent_time
        if time_passed.total_seconds() < 60:
            remaining = 60 - int(time_passed.total_seconds())
            return {
                "status": False,
                "message": f"Please wait {remaining} seconds before requesting a new OTP."
            }

    otp = generate_otp()
    expiry = datetime.utcnow() + timedelta(minutes=5)

    user.otp = otp
    user.otp_expiry = expiry
    user.last_otp_sent_time = datetime.utcnow()
    user.otp_attempts = 0
    db.commit()

    send_otp_email(user.email, otp)

    return {"status": True, "message": "New OTP sent successfully."}



# ==================================================================
# LOGIN (ONLY IF VERIFIED)
# ==================================================================
@router.post("/login", response_model=LoginResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):

    user = db.query(User).filter(User.email == data.email.lower()).first()

    if not user or not verify_password(data.password, user.password):
        return {
            "status": False,
            "message": "Invalid email or password",
            "token": None,
            "user": None
        }

    if not user.is_verified:
        return {
            "status": False,
            "message": "Email not verified. Please complete OTP verification.",
            "token": None,
            "user": None
        }

    token = create_token(user.id)

    return {
        "status": True,
        "message": "Login successful",
        "token": token,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }




# ==================================================================
# ?? FORGOT PASSWORD – SEND OTP
# ==================================================================
@router.post("/forgot-password")
def forgot_password(
    data: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(User.email == data.email.lower()).first()

    if not user:
        return {"status": False, "message": "Email not found"}

    otp = generate_otp()
    expiry = datetime.utcnow() + timedelta(minutes=5)

    user.reset_otp = otp
    user.reset_otp_expiry = expiry
    user.reset_attempts = 0
    db.commit()

    send_otp_email(user.email, otp)

    return {
        "status": True,
        "message": "Password reset OTP sent to your email"
    }



# ==================================================================
# ?? RESET PASSWORD – VERIFY OTP + CHANGE PASSWORD
# ==================================================================

@router.post("/reset-password")
def reset_password(data: ResetPasswordRequest, db: Session = Depends(get_db)):

    user = db.query(User).filter(User.email == data.email.lower()).first()

    if not user:
        return {"status": False, "message": "User not found"}

    # Expired?
    if user.reset_otp_expiry and user.reset_otp_expiry < datetime.utcnow():
        return {"status": False, "message": "OTP expired. Please request a new one."}

    # Wrong OTP
    if user.reset_otp != data.otp:
        user.reset_attempts += 1

        if user.reset_attempts >= 3:
            user.reset_otp = None
            user.reset_otp_expiry = None
            db.commit()
            return {"status": False, "message": "Too many wrong attempts. Request OTP again."}

        db.commit()
        remaining = 3 - user.reset_attempts
        return {"status": False, "message": f"Invalid OTP. {remaining} attempts remaining."}

    # Password match validation
    if data.new_password != data.confirm_password:
        return {"status": False, "message": "Passwords do not match"}

    # Reset password
    user.password = hash_password(data.new_password)
    user.reset_otp = None
    user.reset_otp_expiry = None
    user.reset_attempts = 0
    db.commit()

    return {"status": True, "message": "Password reset successfully"}


# ==================================================================
# ?? change-password
# ==================================================================


@router.post("/change-password")
def change_password(
    data: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # Check old password
    if not verify_password(data.old_password, current_user.password):
        return {"status": False, "message": "Old password is incorrect"}

    # New passwords must match
    if data.new_password != data.confirm_password:
        return {"status": False, "message": "New passwords do not match"}

    # Update password
    current_user.password = hash_password(data.new_password)
    db.commit()

    return {"status": True, "message": "Password changed successfully"}


# ==================================================================
# ?? delete-account
# ==================================================================

@router.delete("/delete-account")
def delete_account(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    user = db.query(User).filter(User.id == current_user.id).first()

    if not user:
        return {"status": False, "message": "User not found"}

    if user.is_deleted:
        return {"status": False, "message": "Account already deleted"}

    # Soft delete user
    user.is_deleted = True
    user.deleted_at = datetime.utcnow()
    db.commit()

    # Send account deletion email
    try:
        send_otp_email(
            user.email,
            "Your account on AI SaaS has been permanently deleted.\n\n"
            "If this wasn't you, please contact support immediately."
        )
    except:
        pass  # fail-safe

    return {"status": True, "message": "Account deleted successfully"}


# ==================================================================
# ?? edit-profile
# ==================================================================
@router.put("/edit-profile")
def edit_profile(
    data: EditProfileRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Update name
    if data.name:
        current_user.name = data.name.strip()

    # Email change (check duplicate)
    if data.email and data.email.lower() != current_user.email:
        existing = db.query(User).filter(User.email == data.email.lower()).first()
        if existing:
            return {"status": False, "message": "Email already in use"}
        current_user.email = data.email.lower()

    # Contact update
    if data.contact:
        current_user.contact = data.contact

    # Country Code
    if data.country_code:
        current_user.country_code = data.country_code

    # Location update
    if data.location:
        current_user.location = data.location

    # Address update
    if data.address:
        current_user.address = data.address

    db.commit()
    db.refresh(current_user)

    return {
        "status": True,
        "message": "Profile updated successfully",
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "email": current_user.email,
            "contact": current_user.contact,
            "country_code": current_user.country_code,
            "location": current_user.location,
            "address": current_user.address
        }
    }




@router.get("/profile")
def get_profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "status": True,
        "message": "Profile fetched successfully",
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "email": current_user.email,
            "contact": current_user.contact,
            "country_code": current_user.country_code,
            "location": current_user.location,
            "address": current_user.address,
            "is_verified": current_user.is_verified,
            "is_deleted": current_user.is_deleted
        }
    }


