import shutil
import os
import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.resume import Resume
from app.auth.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/resume", tags=["Resume"])

# =========================
# PATH CONFIG
# =========================
BASE_UPLOAD_DIR = "/home/ubuntu/alresume/uploads/resumes"
PUBLIC_UPLOAD_URL = "https://api.jobhuntersa.co.za/uploads/resumes"

os.makedirs(BASE_UPLOAD_DIR, exist_ok=True)


# =====================================================
# UPLOAD RESUME (ONLY ONE ACTIVE)
# =====================================================
@router.post("/upload")
def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    user_id = user.id

    # ?? STEP 1: Soft delete old resume (if exists)
    old_resume = db.query(Resume).filter(
        Resume.user_id == user_id,
        Resume.is_deleted == False
    ).first()

    if old_resume:
        old_resume.is_deleted = True
        old_resume.deleted_at = datetime.utcnow()

        # Delete old file from disk
        try:
            old_filename = old_resume.file_path.split("/")[-1]
            old_file_path = os.path.join(
                BASE_UPLOAD_DIR,
                f"user_{user_id}",
                old_filename
            )
            if os.path.exists(old_file_path):
                os.remove(old_file_path)
        except Exception:
            pass  # safety – do not fail upload

    # ?? STEP 2: Save new resume
    user_folder = os.path.join(BASE_UPLOAD_DIR, f"user_{user_id}")
    os.makedirs(user_folder, exist_ok=True)

    ext = os.path.splitext(file.filename)[1]
    filename = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(user_folder, filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # ?? STEP 3: Public URL
    public_url = f"{PUBLIC_UPLOAD_URL}/user_{user_id}/{filename}"

    resume = Resume(
        user_id=user_id,
        file_name=file.filename,
        file_path=public_url,   # ? store only public URL
        is_deleted=False
    )

    db.add(resume)
    db.commit()
    db.refresh(resume)

    return {
        "status": True,
        "message": "Resume uploaded successfully (old resume replaced)",
        "resume_id": resume.id,
        "resume_url": public_url
    }


# =====================================================
# GET MY ACTIVE RESUME
# =====================================================
@router.get("/my-resumes")
def get_my_resumes(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    resumes = db.query(Resume).filter(
        Resume.user_id == user.id,
        Resume.is_deleted == False
    ).all()

    if not resumes:
        return {
            "status": True,
            "total": 0,
            "message": "No resume uploaded yet",
            "resumes": []
        }

    return {
        "status": True,
        "total": len(resumes),
        "resumes": [
            {
                "id": r.id,
                "file_name": r.file_name,
                "resume_url": r.file_path,
                "uploaded_at": r.uploaded_at
            }
            for r in resumes
        ]
    }


@router.delete("/resumedelete")
def soft_delete_resume(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    resume = db.query(Resume).filter(
        Resume.user_id == user.id,
        Resume.is_deleted == False
    ).first()

    if not resume:
        return {
            "status": False,
            "message": "No active resume found to delete"
        }

    # ?? Soft delete
    resume.is_deleted = True
    resume.deleted_at = datetime.utcnow()

    # ?? Optional: delete file from disk
    try:
        filename = resume.file_path.split("/")[-1]
        file_path = os.path.join(
            BASE_UPLOAD_DIR,
            f"user_{user.id}",
            filename
        )
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception:
        pass  # safety

    db.commit()

    return {
        "status": True,
        "message": "Resume deleted successfully"
    }
