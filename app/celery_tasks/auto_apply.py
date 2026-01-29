import os
import uuid
import logging
from sqlalchemy.orm import Session

from app.celery_app import celery_app
from app.database import SessionLocal
from app.models.user import User
from app.models.resume import Resume
from app.models.scrap import JobPost
from app.models.job_application import JobApplication
from app.routes.simple_post import send_application_email
from app.routes.demo_auto_apply import (
    get_local_path_from_url,
    extract_resume_text,
    create_temp_cv_copy,
    generate_ai_cover_letter,
)

logger = logging.getLogger(__name__)

@celery_app.task(
    name="app.celery_tasks.auto_apply.auto_apply_from_recommended_task",
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=30,
    retry_kwargs={"max_retries": 3},
)
def auto_apply_from_recommended_task(self, user_id: int, limit: int):
    db: Session = SessionLocal()

    try:
        logger.info(f"Auto-apply started | user_id={user_id} | limit={limit}")

        user = db.query(User).get(user_id)
        if not user:
            logger.warning("User not found")
            return {"status": False, "reason": "User not found"}

        resume = (
            db.query(Resume)
            .filter(Resume.user_id == user.id, Resume.is_deleted == False)
            .order_by(Resume.uploaded_at.desc())
            .first()
        )

        if not resume:
            logger.warning("No resume found")
            return {"status": False, "reason": "No resume"}

        resume_path = get_local_path_from_url(resume.file_path)
        if not os.path.exists(resume_path):
            logger.error(f"Resume missing at {resume_path}")
            return {"status": False, "reason": "Resume missing"}

        resume_text = extract_resume_text(resume.file_path)

        jobs = (
            db.query(JobPost)
            .filter(JobPost.email.isnot(None))
            .order_by(JobPost.created_at.desc())
            .limit(50)
            .all()
        )

        applied = []

        for job in jobs:
            if len(applied) >= limit:
                break

            already = (
                db.query(JobApplication)
                .filter(
                    JobApplication.user_id == user.id,
                    JobApplication.job_email == job.email,
                )
                .first()
            )
            if already:
                continue

            job_title = job.job_title_normalized or job.job_title_raw

            cover_letter = generate_ai_cover_letter(
                user_name=user.name,
                job_title=job_title,
                resume_text=resume_text,
                matched_skills=[]
            )

            application = JobApplication(
                user_id=user.id,
                user_name=user.name,
                user_email=user.email,
                job_title=job_title,
                job_email=job.email,
                email_body=cover_letter,
                cv_filename=resume.file_name
            )

            db.add(application)
            db.commit()
            db.refresh(application)

            temp_cv = create_temp_cv_copy(resume_path)

            logger.info(f"Sending email to {job.email}")

            send_application_email(
                job.email,
                user.name,
                user.email,
                job_title,
                cover_letter,
                temp_cv,
                resume.file_name
            )

            applied.append(job.id)

        logger.info(f"Auto-apply completed | applied={len(applied)}")

        return {
            "status": True,
            "total_applied": len(applied),
            "job_ids": applied
        }

    except Exception as e:
        logger.exception("Auto-apply task failed")
        raise e

    finally:
        db.close()
