import uuid
import os
import smtplib
from email.message import EmailMessage
from typing import Optional
import logging
from fastapi import (
    APIRouter,
    Depends,
    UploadFile,
    File,
    Form,
    HTTPException,
    BackgroundTasks
)
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth.dependencies import get_current_user
from app.models.user import User
from app.models.job_application import JobApplication
from app.models.resume import Resume


router = APIRouter(prefix="/posts", tags=["Job Apply"])

# =====================================================
# PATHS
# =====================================================
BASE_UPLOAD_DIR = "/home/ubuntu/alresume/uploads/applications"
BASE_UPLOAD_URL = "https://api.jobhuntersa.co.za/uploads/applications"

RESUME_PUBLIC_BASE = "https://api.jobhuntersa.co.za"
RESUME_LOCAL_BASE = "/home/ubuntu/alresume"

# =====================================================
# SMTP CONFIG
# =====================================================
SMTP_SERVER = "smtpout.secureserver.net"
SMTP_PORT = 587
SMTP_USERNAME = "hello@jobhuntersa.co.za"
SMTP_PASSWORD = "Mitchley123!"   # ?? ENV in prod


# =====================================================
# HELPER: URL ? LOCAL FILE PATH
# =====================================================
def get_local_path_from_url(file_path: str) -> str:
    """
    Convert resume public URL to local filesystem path
    """
    if file_path.startswith("http"):
        return file_path.replace(RESUME_PUBLIC_BASE, RESUME_LOCAL_BASE)
    return file_path


# =====================================================
# EMAIL SENDER (TEMP FILE DELETE SAFE)
# =====================================================
logger = logging.getLogger(__name__)

def send_application_email(
    job_email: str,
    user_name: str,
    user_email: str,
    job_title: str,
    email_body: str,
    cv_path: str,
    cv_filename: str
):
    logger.info("?? EMAIL SEND START")
    logger.info(f"To        : {job_email}")
    logger.info(f"Job Title : {job_title}")
    logger.info(f"User      : {user_name} <{user_email}>")
    logger.info(f"CV Path   : {cv_path}")

    try:
        msg = EmailMessage()
        msg["Subject"] = f"Application for {job_title}"
        msg["From"] = f"{user_name} <{SMTP_USERNAME}>"
        msg["To"] = job_email
        msg["Reply-To"] = user_email

        msg.set_content(email_body)

        with open(cv_path, "rb") as f:
            msg.add_attachment(
                f.read(),
                maintype="application",
                subtype="pdf",
                filename=cv_filename
            )

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)

        logger.info("? EMAIL SENT SUCCESSFULLY")

    except Exception as e:
        logger.error("? EMAIL FAILED")
        logger.error(f"Reason: {str(e)}")
        raise

    finally:
        if os.path.exists(cv_path):
            os.remove(cv_path)
            logger.info("?? TEMP CV FILE DELETED")

# =====================================================
# APPLY JOB API (UPDATED)
# =====================================================
@router.post("/apply-job")
async def apply_job(
    background_tasks: BackgroundTasks,
    job_email: str = Form(...),
    user_name: str = Form(...),
    user_email: str = Form(...),
    job_title: str = Form(...),
    email_body: str = Form(...),
    cv: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    try:
        os.makedirs(BASE_UPLOAD_DIR, exist_ok=True)

        # =================================================
        # 1. GET CV (UPLOAD OR DATABASE)  ? CV MANDATORY
        # =================================================
        if cv:
            ext = os.path.splitext(cv.filename)[1]
            filename = f"{uuid.uuid4()}{ext}"
            permanent_path = os.path.join(BASE_UPLOAD_DIR, filename)

            with open(permanent_path, "wb") as f:
                f.write(await cv.read())

            original_filename = cv.filename

        else:
            resume = (
                db.query(Resume)
                .filter(
                    Resume.user_id == user.id,
                    Resume.is_deleted == False
                )
                .order_by(Resume.uploaded_at.desc())
                .first()
            )

            if not resume:
                raise HTTPException(
                    status_code=400,
                    detail={
                        "status": False,
                        "message": "Resume is required. Please upload your CV before applying."
                    }
                )

            permanent_path = get_local_path_from_url(resume.file_path)
            filename = resume.file_name
            original_filename = resume.file_name

        # =================================================
        # 2. SAVE APPLICATION IN DB
        # =================================================
        application = JobApplication(
            user_id=user.id,
            user_name=user_name,
            user_email=user_email,
            job_title=job_title,
            job_email=job_email,
            email_body=email_body,
            cv_filename=filename
        )

        db.add(application)
        db.commit()
        db.refresh(application)

        # =================================================
        # 3. CREATE TEMP COPY FOR EMAIL
        # =================================================
        temp_path = f"{permanent_path}.tmp"

        with open(permanent_path, "rb") as src, open(temp_path, "wb") as dst:
            dst.write(src.read())

        # =================================================
        # 4. SEND EMAIL (BACKGROUND)
        # =================================================
        background_tasks.add_task(
            send_application_email,
            job_email,
            user_name,
            user_email,
            job_title,
            email_body,
            temp_path,
            original_filename
        )

        return {
            "status": True,
            "message": "Application submitted successfully",
            "application_id": application.id
        }

    except HTTPException as e:
        db.rollback()
        raise e

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail={
                "status": False,
                "message": "Something went wrong while applying for the job"
            }
        )


# =====================================================
# GET MY APPLICATIONS (UNCHANGED)
# =====================================================
@router.get("/my-applications")
def my_applications(
    page: int = 1,
    limit: int = 10,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    if page < 1 or limit < 1:
        raise HTTPException(status_code=400, detail="Page and limit must be greater than 0")

    offset = (page - 1) * limit

    total = (
        db.query(JobApplication)
        .filter(JobApplication.user_id == user.id)
        .count()
    )

    applications = (
        db.query(JobApplication)
        .filter(JobApplication.user_id == user.id)
        .order_by(JobApplication.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "status": True,
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": (total + limit - 1) // limit,
        "applications": [
            {
                "id": a.id,
                "job_title": a.job_title,
                "user_name": a.user_name,
                "user_email": a.user_email,
                "job_email": a.job_email,
                "email_body": a.email_body,
                "applied_at": a.created_at,
                "match_score_percent": a.match_score_percent,
                "cv_url": f"{BASE_UPLOAD_URL}/{a.cv_filename}"
            }
            for a in applications
        ]
    }
