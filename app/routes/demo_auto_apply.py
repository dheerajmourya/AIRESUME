import os
import re
import json
import logging
from app.models.job_application import JobApplication
from app.routes.simple_post import send_application_email
import pytesseract
from pdf2image import convert_from_path
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session, defer
from openai import OpenAI
from pdfminer.high_level import extract_text
from pdfminer.pdfparser import PDFParser
from pdfminer.pdfdocument import PDFDocument

from app.database import get_db
from app.models.resume import Resume
from app.models.scrap import JobPost
from app.models.user import User
from app.auth.dependencies import get_current_user

# ============================================================
# LOGGING CONFIG
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

# ============================================================
# ROUTER
# ============================================================

router = APIRouter(prefix="/auto-apply", tags=["Auto Apply"])

client = OpenAI(api_key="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")

# ============================================================
# PATH CONFIG
# ============================================================

RESUME_PUBLIC_BASE = "https://api.jobhuntersa.co.za/uploads"
RESUME_LOCAL_BASE = "/home/ubuntu/alresume/uploads"

# ============================================================
# HELPERS
# ============================================================

def get_local_path_from_url(file_path: str) -> str:
    if not file_path:
        return ""
    if file_path.startswith("http"):
        return file_path.replace(RESUME_PUBLIC_BASE, RESUME_LOCAL_BASE)
    return file_path


def detect_pdf_type(local_path: str) -> str:
    try:
        with open(local_path, "rb") as f:
            parser = PDFParser(f)
            doc = PDFDocument(parser)
            if not doc.is_extractable:
                return "scanned_or_image_pdf"

        text = extract_text(local_path) or ""
        if len(text.strip()) < 100:
            return "scanned_or_image_pdf"

        return "text_based_pdf"
    except Exception as e:
        return f"error_reading_pdf: {str(e)}"


def ocr_extract_text_from_pdf(pdf_path: str) -> str:
    """
    OCR fallback for scanned/image PDFs
    """
    try:
        images = convert_from_path(pdf_path, dpi=300)
        text_blocks = []

        for img in images:
            text = pytesseract.image_to_string(img)
            if text:
                text_blocks.append(text)

        return "\n".join(text_blocks).strip()
    except Exception as e:
        logger.error(f"OCR failed: {str(e)}")
        return ""


def extract_resume_text(file_path: str) -> str:
    local_path = get_local_path_from_url(file_path)

    logger.info("=== RESUME DEBUG START ===")
    logger.info(f"DB file_path      : {file_path}")
    logger.info(f"Mapped local_path : {local_path}")

    if not local_path or not os.path.exists(local_path):
        logger.warning("Resume file does not exist on server")
        return ""

    pdf_type = detect_pdf_type(local_path)
    logger.info(f"Detected PDF type : {pdf_type}")

    # ?? TEXT BASED
    if pdf_type == "text_based_pdf":
        try:
            text = extract_text(local_path)
            logger.info(f"Extracted text length (pdfminer): {len(text or '')}")
            return text or ""
        except Exception as e:
            logger.error(f"PDF extract error: {str(e)}")
            return ""

    # ?? OCR FALLBACK
    logger.warning("Running OCR for scanned/image-based PDF")
    ocr_text = ocr_extract_text_from_pdf(local_path)
    logger.info(f"Extracted text length (OCR): {len(ocr_text or '')}")

    return ocr_text or ""


def build_prompt(resume_text: str) -> str:
    return f"""
You are an ATS system.

Extract ONLY technical / professional skills and ONE job role.

Rules:
- Ignore soft skills
- Ignore education
- Ignore location
- OUTPUT JSON ONLY

FORMAT:
{{
  "role": "string",
  "skills": ["skill1", "skill2"]
}}

Resume:
{resume_text}
"""


def safe_extract_ai_json(text: str) -> dict:
    try:
        return json.loads(text)
    except Exception:
        pass

    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        try:
            return json.loads(match.group())
        except Exception:
            pass

    return {"role": "unknown", "skills": []}


def normalize_ai_output(data: dict) -> dict:
    role = (
        data.get("role")
        or data.get("predicted_role")
        or data.get("job_role")
        or "unknown"
    )

    skills = (
        data.get("skills")
        or data.get("technical_skills")
        or data.get("key_skills")
        or []
    )

    return {
        "role": role.strip().lower(),
        "skills": [s.strip().lower() for s in skills if isinstance(s, str)]
    }


def job_to_dict(job: JobPost) -> dict:
    return {
        "id": job.id,
        "source": job.source,
        "country": job.country,
        "job_title_raw": job.job_title_raw,
        "job_title_normalized": job.job_title_normalized,
        "job_category": job.job_category,
        "seniority": job.seniority,
        "city": job.city,
        "province": job.province,
        "email": job.email,
        "phone": job.phone,
        "job_data": job.job_data,
        "post_url": job.post_url,
        "created_at": job.created_at.isoformat() if job.created_at else None,
    }

# ============================================================
# RECOMMENDED JOBS
# ============================================================

@router.get("/jobs/recommended")
def recommended_jobs(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    # ?? ACTIVE resume of logged-in user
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
        return {
            "user_id": user.id,
            "active_resume_id": None,
            "resume_role": None,
            "resume_skills": [],
            "total_jobs_found": 0,
            "overall_match_score_percent": 0,
            "recommended_jobs": [],
            "warning": "No active resume found."
        }

    resume_text = extract_resume_text(resume.file_path)

    if not resume_text.strip():
        return {
            "user_id": user.id,
            "active_resume_id": resume.id,
            "resume_role": None,
            "resume_skills": [],
            "total_jobs_found": 0,
            "overall_match_score_percent": 0,
            "recommended_jobs": [],
            "warning": "Resume is scanned/image-based or unreadable."
        }

    # ?? AI resume analysis
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": build_prompt(resume_text)}],
        temperature=0
    )

    ai_data = normalize_ai_output(
        safe_extract_ai_json(response.choices[0].message.content)
    )

    resume_role = ai_data["role"]
    resume_skills = ai_data["skills"]
    total_resume_skills = len(resume_skills)

    # ?? Fetch valid jobs only
    jobs = (
        db.query(JobPost)
        .options(
            defer(JobPost.job_data),
            defer(JobPost.created_at)
        )
        .filter(JobPost.job_title_raw.isnot(None))
        .all()
    )

    def normalize_text(text: str) -> str:
        return (
            text.lower()
            .replace("&", "and")
            .replace("-", " ")
            .replace("_", " ")
        )

    recommended = []

    for job in jobs:
        job_post_text = ""
        if isinstance(job.job_data, dict):
            job_post_text = job.job_data.get("post_text", "")

        searchable_text = normalize_text(" ".join(filter(None, [
            job.job_title_raw,
            job.job_title_normalized,
            job.job_category,
            job.seniority,
            job.city,
            job.province,
            job_post_text
        ])))

        matched_skills = []

        for skill in resume_skills:
            words = normalize_text(skill).split()
            if not words:
                continue

            matched_words = [w for w in words if w in searchable_text]
            if len(matched_words) / len(words) >= 0.5:
                matched_skills.append(skill)

        matched_count = len(matched_skills)

        skill_match_percent = round(
            (matched_count / max(total_resume_skills, 1)) * 100
        )

        role_match_bonus = 30 if resume_role in normalize_text(job.job_title_raw) else 0
        final_score = min(skill_match_percent + role_match_bonus, 100)

        if final_score < 20:
            continue

        recommended.append({
            "match_score_percent": final_score,
            "skill_match_percent": skill_match_percent,
            "role_match_bonus": role_match_bonus,
            "matched_skills_count": matched_count,
            "total_resume_skills": total_resume_skills,
            "matched_skills": matched_skills,
            "job": job_to_dict(job)
        })

    # ?? SORT JOBS
    recommended.sort(key=lambda x: x["match_score_percent"], reverse=True)

    # ?? OVERALL MATCH SCORE (AVERAGE)
    overall_match_score_percent = 0
    if recommended:
        total_score = sum(
            job["match_score_percent"] for job in recommended
        )
        overall_match_score_percent = round(
            total_score / len(recommended)
        )

    return {
        "user_id": user.id,
        "active_resume_id": resume.id,
        "resume_role": resume_role,
        "resume_skills": resume_skills,
        "total_jobs_found": len(recommended),
        "overall_match_score_percent": overall_match_score_percent,
        "recommended_jobs": recommended
    }


# .......................................

def get_recommended_jobs_internal(db: Session, user: User) -> dict:
    """
    Internal reusable recommended jobs logic
    """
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
        return {
            "resume": None,
            "recommended": []
        }

    resume_text = extract_resume_text(resume.file_path)
    if not resume_text.strip():
        return {
            "resume": resume,
            "recommended": []
        }

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": build_prompt(resume_text)}],
        temperature=0
    )

    ai_data = normalize_ai_output(
        safe_extract_ai_json(response.choices[0].message.content)
    )

    resume_role = ai_data["role"]
    resume_skills = ai_data["skills"]
    total_resume_skills = len(resume_skills)

    jobs = (
        db.query(JobPost)
        .filter(
            JobPost.job_title_raw.isnot(None),
            JobPost.email.isnot(None)
        )
        .all()
    )

    def normalize_text(text: str) -> str:
        return (
            text.lower()
            .replace("&", "and")
            .replace("-", " ")
            .replace("_", " ")
        )

    recommended = []

    for job in jobs:
        searchable_text = normalize_text(" ".join(filter(None, [
            job.job_title_raw,
            job.job_title_normalized,
            job.job_category,
            job.seniority,
            job.city,
            job.province,
            (job.job_data or {}).get("post_text", "")
        ])))

        matched_skills = []
        for skill in resume_skills:
            words = normalize_text(skill).split()
            if not words:
                continue
            matched_words = [w for w in words if w in searchable_text]
            if len(matched_words) / len(words) >= 0.5:
                matched_skills.append(skill)

        skill_match_percent = round(
            (len(matched_skills) / max(total_resume_skills, 1)) * 100
        )

        role_bonus = 30 if resume_role in normalize_text(job.job_title_raw) else 0
        final_score = min(skill_match_percent + role_bonus, 100)

        if final_score < 20:
            continue

        recommended.append({
            "match_score_percent": final_score,
            "job": job
        })

    return {
        "resume": resume,
        "recommended": recommended
    }


@router.post("/auto-apply-from-recommended")
def auto_apply_from_recommended(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    data = get_recommended_jobs_internal(db, user)

    resume = data["resume"]
    recommended = data["recommended"]

    if not resume or not recommended:
        return {
            "status": False,
            "message": "No recommended jobs available for auto apply."
        }

    resume_path = get_local_path_from_url(resume.file_path)
    if not os.path.exists(resume_path):
        raise HTTPException(
            status_code=400,
            detail="Resume file missing on server."
        )

    applied = []
    skipped = []

    for item in recommended:
        job = item["job"]

        if not job.email:
            skipped.append({
                "job_id": job.id,
                "reason": "Job email missing"
            })
            continue

        job_title = job.job_title_normalized or job.job_title_raw

        email_body = f"""
Dear Hiring Manager,

I am applying for the position of {job_title}.

Please find my resume attached for your consideration.
I believe my profile matches your requirements.

Kind regards,
{user.full_name if hasattr(user, "full_name") else user.email}
"""

        # Save application
        application = JobApplication(
            user_id=user.id,
            user_name=user.full_name if hasattr(user, "full_name") else "Applicant",
            user_email=user.email,
            job_title=job_title,
            job_email=job.email,
            email_body=email_body,
            cv_filename=resume.file_name
        )

        db.add(application)
        db.commit()
        db.refresh(application)

        # Temp CV copy
        temp_path = f"{resume_path}.tmp"
        with open(resume_path, "rb") as src, open(temp_path, "wb") as dst:
            dst.write(src.read())

        # Send email
        background_tasks.add_task(
            send_application_email,
            job.email,
            application.user_name,
            user.email,
            job_title,
            email_body,
            temp_path,
            resume.file_name
        )

        applied.append({
            "job_id": job.id,
            "job_title": job_title,
            "match_score_percent": item["match_score_percent"],
            "application_id": application.id
        })

    return {
        "status": True,
        "message": "Auto apply completed using recommended jobs",
        "total_recommended": len(recommended),
        "total_applied": len(applied),
        "applied_jobs": applied,
        "skipped_jobs": skipped
    }
