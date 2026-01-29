import uuid
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
import smtplib
from email.message import EmailMessage
import tempfile
import os

from app.database import get_db
from app.auth.dependencies import get_current_user
from app.models.user import User
from app.models.job_application import JobApplication


router = APIRouter(prefix="/posts", tags=["Job Apply"])

BASE_UPLOAD_DIR = "/home/ubuntu/alresume/uploads/applications"
BASE_UPLOAD_URL = "https://api.jobhuntersa.co.za/uploads/applications"

# =========================
# SMTP CONFIG
# =========================
SMTP_SERVER = "smtpout.secureserver.net"
SMTP_PORT = 587
SMTP_USERNAME = "hello@jobhuntersa.co.za"
SMTP_PASSWORD = "Mitchley123!"   # ⚠️ ENV in prod


# =========================
# EMAIL SENDER FUNCTION
# =========================
def send_application_email(
    job_email: str,
    user_name: str,
    user_email: str,
    job_title: str,
    email_body: str,
    cv_path: str,
    cv_filename: str
):
    try:
        msg = EmailMessage()
        msg["Subject"] = f"Application for {job_title}"
        msg["From"] = f"{user_name} via JobHunterSA <{SMTP_USERNAME}>"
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

    finally:
        if os.path.exists(cv_path):
            os.remove(cv_path)


# =========================
# APPLY JOB API (SAVE + EMAIL)
# =========================
@router.post("/apply-job")
async def apply_job(
    background_tasks: BackgroundTasks,
    job_email: str = Form(...),
    user_name: str = Form(...),
    user_email: str = Form(...),
    job_title: str = Form(...),
    email_body: str = Form(...),
    cv: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    try:
                # -------------------------
        # SAVE CV PERMANENTLY
        # -------------------------
        os.makedirs(BASE_UPLOAD_DIR, exist_ok=True)

        suffix = os.path.splitext(cv.filename)[1]
        filename = f"{uuid.uuid4()}{suffix}"
        cv_path = os.path.join(BASE_UPLOAD_DIR, filename)

        with open(cv_path, "wb") as f:
            f.write(await cv.read())


        application = JobApplication(
            user_id=user.id,
            user_name=user_name,
            user_email=user_email,
            job_title=job_title,
            job_email=job_email,
            email_body=email_body,
            cv_filename=unique_name
        )

        db.add(application)
        db.commit()
        db.refresh(application)

        background_tasks.add_task(
            send_application_email,
            job_email,
            user_name,
            user_email,
            job_title,
            email_body,
            final_path,
            cv.filename
        )

        return {
            "status": True,
            "message": "Application submitted successfully",
            "application_id": application.id
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))





# BASE_UPLOAD_URL = "https://api.jobhuntersa.co.za/uploads/resumes"

@router.get("/my-applications")
def my_applications(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    applications = (
        db.query(JobApplication)
        .filter(JobApplication.user_id == user.id)
        .order_by(JobApplication.created_at.desc())
        .all()
    )

    return {
        "status": True,
        "total": len(applications),
        "applications": [
            {
                "id": a.id,
                "job_title": a.job_title,
                "user_name": a.user_name,
                "user_email": a.user_email,
                "job_email": a.job_email,
                "email_body": a.email_body,
                "applied_at": a.created_at,

                # ✅ FULL PDF URL
                "cv_url": f"{BASE_UPLOAD_URL}/{a.cv_filename}"
            }
            for a in applications
        ]
    }