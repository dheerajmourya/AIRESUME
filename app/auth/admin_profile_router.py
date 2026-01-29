# app/auth/admin_profile_router.py
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Form
from sqlalchemy.orm import Session
import os
import uuid
from datetime import datetime

from app.database import get_db
from app.models.admin import Admin
from app.auth.admin_dependencies import get_current_admin
from app.config import settings

router = APIRouter(prefix="/admin/profile", tags=["Admin Profile"])

UPLOAD_DIR = "uploads/admins"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# =====================================================
# ✅ GET ADMIN PROFILE
# =====================================================
@router.get("")
def get_admin_profile(
    admin=Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    admin_obj = db.query(Admin).filter(Admin.id == int(admin["sub"])).first()

    if not admin_obj:
        raise HTTPException(status_code=404, detail="Admin not found")

    photo_url = None
    if admin_obj.photo:
        photo_url = f"{settings.BASE_URL}/{admin_obj.photo}"

    return {
        "id": admin_obj.id,
        "name": admin_obj.name,
        "email": admin_obj.email,
        "photo": photo_url,
        "created_at": admin_obj.created_at.isoformat() if admin_obj.created_at else None
    }


# =====================================================
# ✅ UPDATE ADMIN PROFILE (NAME + PHOTO)
# =====================================================
@router.post("")
def update_admin_profile(
    name: str = Form(None),
    photo: UploadFile = File(None),
    admin=Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    admin_obj = db.query(Admin).filter(Admin.id == int(admin["sub"])).first()

    if not admin_obj:
        raise HTTPException(status_code=404, detail="Admin not found")

    # -------------------------
    # 🔄 Update Name
    # -------------------------
    if name:
        admin_obj.name = name.strip()

    # -------------------------
    # 📸 Upload Photo
    # -------------------------
    if photo:
        ext = photo.filename.split(".")[-1]
        filename = f"admin_{admin_obj.id}_{uuid.uuid4().hex}.{ext}"
        file_path = os.path.join(UPLOAD_DIR, filename)

        # delete old photo
        if admin_obj.photo and os.path.exists(admin_obj.photo):
            os.remove(admin_obj.photo)

        with open(file_path, "wb") as f:
            f.write(photo.file.read())

        admin_obj.photo = file_path

    admin_obj.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(admin_obj)

    return {
        "status": True,
        "message": "Admin profile updated successfully",
        "name": admin_obj.name,
        "photo": f"{settings.BASE_URL}/{admin_obj.photo}" if admin_obj.photo else None
    }



