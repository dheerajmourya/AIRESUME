from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from jose import jwt
from datetime import datetime, timedelta
import os
import uuid

from app.database import get_db
from app.models.admin import Admin
from app.config import settings
from passlib.context import CryptContext
from app.auth.admin_schemas import (
    AdminRegisterRequest,
    AdminLoginRequest,
    AdminLoginResponse,
    AdminProfileUpdateRequest,
    AdminProfileResponse
)
from app.auth.admin_dependencies import get_current_admin

router = APIRouter(prefix="/admin", tags=["Admin Auth"])

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

UPLOAD_DIR = "uploads/admins"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_admin_token(admin_id: int):
    payload = {
        "sub": str(admin_id),
        "role": "admin",
        "exp": datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRY)
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGO)


@router.post("/register")
def admin_register(data: AdminRegisterRequest, db: Session = Depends(get_db)):

    existing = db.query(Admin).filter(Admin.email == data.email.lower()).first()
    if existing:
        return {"status": False, "message": "Admin already exists"}

    admin = Admin(
        name=data.name.strip(),
        email=data.email.lower(),
        password=hash_password(data.password)
    )

    db.add(admin)
    db.commit()
    db.refresh(admin)

    return {
        "status": True,
        "message": "Admin registered successfully",
        "admin_id": admin.id
    }


@router.post("/login", response_model=AdminLoginResponse)
def admin_login(data: AdminLoginRequest, db: Session = Depends(get_db)):

    admin = db.query(Admin).filter(Admin.email == data.email.lower()).first()

    if not admin or not verify_password(data.password, admin.password):
        return {
            "status": False,
            "message": "Invalid email or password",
            "token": None
        }

    if not admin.is_active:
        return {
            "status": False,
            "message": "Admin account disabled",
            "token": None
        }

    token = create_admin_token(admin.id)

    return {
        "status": True,
        "message": "Admin login successful",
        "token": token
    }


