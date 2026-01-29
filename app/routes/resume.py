import shutil
from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session
from datetime import datetime
import os, uuid

from app.database import get_db
from app.models.resume import Resume
from app.auth.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/resume", tags=["Resume"])

BASE_UPLOAD_DIR = "uploads/resumes"
os.makedirs(BASE_UPLOAD_DIR, exist_ok=True)


@router.post("/upload")
def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    user_id = user.id

    # 🔹 STEP 1: Old resume soft delete
    old_resume = db.query(Resume).filter(
        Resume.user_id == user_id,
        Resume.is_deleted == False
    ).first()

    if old_resume:
        old_resume.is_deleted = True
        old_resume.deleted_at = datetime.utcnow()

        # 🔹 OPTIONAL: delete old file from disk
        if os.path.exists(old_resume.file_path):
            os.remove(old_resume.file_path)

    # 🔹 STEP 2: Save new resume
    user_folder = os.path.join(BASE_UPLOAD_DIR, f"user_{user_id}")
    os.makedirs(user_folder, exist_ok=True)

    file_ext = os.path.splitext(file.filename)[1]
    filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(user_folder, filename)

    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    resume = Resume(
        user_id=user_id,
        file_name=file.filename,
        file_path=file_path,
        is_deleted=False
    )

    db.add(resume)
    db.commit()
    db.refresh(resume)

    return {
        "status": True,
        "message": "Resume uploaded successfully (old resume replaced)",
        "resume_id": resume.id
    }


@router.get("/my-resumes")
def get_my_resumes(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    resumes = db.query(Resume).filter(
        Resume.user_id == user.id,
        Resume.is_deleted == False
    ).all()

    return {
        "status": True,
        "total": len(resumes),
        "resumes": [
            {
                "id": r.id,
                "file_name": r.file_name,
                "file_path": r.file_path,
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

    # 🔹 Soft delete
    resume.is_deleted = True
    resume.deleted_at = datetime.utcnow()

    # 🔹 Optional: delete file from disk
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