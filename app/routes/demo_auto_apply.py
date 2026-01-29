import os
import re
import json
import uuid
import logging
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session
from openai import OpenAI
from pdfminer.high_level import extract_text
from pdfminer.pdfparser import PDFParser
from pdfminer.pdfdocument import PDFDocument
from pdf2image import convert_from_path
import pytesseract

from app.database import get_db
from app.models.resume import Resume
from app.models.scrap import JobPost
from app.models.user import User
from app.models.job_application import JobApplication
from app.auth.dependencies import get_current_user
from app.routes.simple_post import send_application_email

# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(level=logging.INFO)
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

def get_local_path_from_url(path: str) -> str:
    if not path:
        return ""
    if path.startswith("http"):
        return path.replace(RESUME_PUBLIC_BASE, RESUME_LOCAL_BASE)
    return path


def detect_pdf_type(path: str) -> str:
    try:
        with open(path, "rb") as f:
            parser = PDFParser(f)
            doc = PDFDocument(parser)
            if not doc.is_extractable:
                return "scanned"
        text = extract_text(path) or ""
        return "scanned" if len(text.strip()) < 100 else "text"
    except:
        return "error"


def ocr_extract_text(path: str) -> str:
    try:
        images = convert_from_path(path, dpi=300)
        return "\n".join(pytesseract.image_to_string(img) for img in images)
    except:
        return ""


def extract_resume_text(file_path: str) -> str:
    local_path = get_local_path_from_url(file_path)
    if not local_path or not os.path.exists(local_path):
        return ""

    pdf_type = detect_pdf_type(local_path)
    if pdf_type == "text":
        return extract_text(local_path) or ""
    return ocr_extract_text(local_path)


def build_prompt(text: str) -> str:
    return f"""
Extract ONLY technical skills and ONE job role.
Return STRICT JSON only.

{{
  "role": "string",
  "skills": ["skill1", "skill2"]
}}

Resume:
{text}
"""


def safe_ai_json(text: str) -> dict:
    try:
        return json.loads(text)
    except:
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass
    return {"role": "unknown", "skills": []}


def normalize_ai(data: dict) -> dict:
    return {
        "role": (data.get("role") or "unknown").lower(),
        "skills": [
            s.strip().lower()
            for s in data.get("skills", [])
            if isinstance(s, str)
        ]
    }


def normalize_text(text: str) -> str:
    return text.lower().replace("&", "and").replace("-", " ").replace("_", " ")


def create_temp_cv_copy(path: str) -> str:
    temp_path = f"{path}.{uuid.uuid4()}.tmp"
    with open(path, "rb") as src, open(temp_path, "wb") as dst:
        dst.write(src.read())
    return temp_path


# ============================================================
# JOB SERIALIZER (?? SAME RESPONSE AS BEFORE)
# ============================================================

def serialize_job(job: JobPost) -> dict:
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
        "created_at": job.created_at
    }






# ============================================================
# INTERNAL RECOMMENDED LOGIC (SINGLE SOURCE)
# ============================================================

def get_recommended_jobs_internal(db: Session, user: User):
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.id, Resume.is_deleted == False)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )

    if not resume:
        return None, []

    resume_text = extract_resume_text(resume.file_path)
    if not resume_text.strip():
        return resume, []

    ai_resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": build_prompt(resume_text)}],
        temperature=0
    )

    ai = normalize_ai(safe_ai_json(ai_resp.choices[0].message.content))
    resume_role = ai["role"]
    resume_skills = ai["skills"]
    total_skills = len(resume_skills)

    jobs = db.query(JobPost).filter(JobPost.job_title_raw.isnot(None)).all()

    recommended = []

    for job in jobs:
        searchable = normalize_text(" ".join(filter(None, [
            job.job_title_raw,
            job.job_title_normalized,
            job.city,
            job.province,
            (job.job_data or {}).get("post_text", "")
        ])))

        matched_skills = []

        for skill in resume_skills:
            words = normalize_text(skill).split()
            if not words:
                continue
            if sum(w in searchable for w in words) / len(words) >= 0.5:
                matched_skills.append(skill)

        matched_count = len(matched_skills)
        skill_pct = round((matched_count / max(total_skills, 1)) * 100)
        role_bonus = 30 if resume_role in normalize_text(job.job_title_raw) else 0
        final_score = min(skill_pct + role_bonus, 100)

        if final_score < 20:
            continue

        recommended.append({
            "match_score_percent": final_score,
            "skill_match_percent": skill_pct,
            "role_match_bonus": role_bonus,
            "matched_skills_count": matched_count,
            "total_resume_skills": total_skills,
            "matched_skills": matched_skills,
            "job": job
        })

    return resume, recommended




def build_cover_letter_prompt(
    user_name: str,
    job_title: str,
    resume_text: str,
    matched_skills: list[str],
):
    return f"""
You are a real professional writing your own job application email,
not an AI.

Write a SHORT, job-specific cover letter that feels genuine and practical,
as if a real candidate is applying via email.

CRITICAL RULES:
- Exactly 4 to 5 short lines (excluding greeting)
- Plain text only (no formatting, no emojis)
- Professional but natural tone
- Do not exaggerate or use buzzwords
- Do not copy resume sentences
- Mention the job title naturally
- Mention at most 23 relevant skills, only if they fit smoothly

WRITING STYLE:
- Clear, human, and confident
- Sounds like a serious applicant
- Ready to paste directly into an email body

MANDATORY START:
- The first line MUST be exactly: "Dear Hiring Manager,"

Candidate Name: {user_name}
Job Title: {job_title}

Relevant Skills:
{", ".join(matched_skills[:3])}

Resume Context (for understanding only):
{resume_text[:1200]}
"""


def generate_ai_cover_letter(
    user_name: str,
    job_title: str,
    resume_text: str,
    matched_skills: list[str],
):
    prompt = build_cover_letter_prompt(
        user_name=user_name,
        job_title=job_title,
        resume_text=resume_text,
        matched_skills=matched_skills
    )

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.35
    )

    content = response.choices[0].message.content.strip()

    # ?? SAFETY: Ensure static greeting
    if not content.lower().startswith("dear hiring manager"):
        content = f"Dear Hiring Manager,\n{content}"

    return content

# ============================================================
# API: RECOMMENDED JOBS (RESPONSE SAME)
# ============================================================

@router.get("/jobs/recommended")
def recommended_jobs(
    page: int = 1,
    limit: int = 10,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    # ?? Get all recommended jobs (already sorted internally)
    resume, recommended = get_recommended_jobs_internal(db, user)

    total_jobs = len(recommended)

    # ?? Pagination math
    if limit <= 0:
        limit = 10
    if page <= 0:
        page = 1

    start = (page - 1) * limit
    end = start + limit

    paginated_jobs = recommended[start:end]

    total_pages = (total_jobs + limit - 1) // limit

    overall = round(
        sum(r["match_score_percent"] for r in recommended) / total_jobs
    ) if total_jobs else 0

    return {
        "user_id": user.id,
        "active_resume_id": resume.id if resume else None,
        "resume_role": None,
        "resume_skills": [],
        "total_jobs_found": total_jobs,
        "overall_match_score_percent": overall,

        # ?? PAGINATION INFO
        "pagination": {
            "current_page": page,
            "limit": limit,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1
        },

        # ?? SAME RESPONSE FORMAT (NO CHANGE)
        "recommended_jobs": [
            {
                "match_score_percent": r["match_score_percent"],
                "skill_match_percent": r["skill_match_percent"],
                "role_match_bonus": r["role_match_bonus"],
                "matched_skills_count": r["matched_skills_count"],
                "total_resume_skills": r["total_resume_skills"],
                "matched_skills": r["matched_skills"],
                "job": serialize_job(r["job"])
            }
            for r in paginated_jobs
        ]
    }

# ============================================================
# API: AUTO APPLY FROM RECOMMENDED
# ============================================================

from fastapi import Query

@router.post("/auto-apply-from-recommended")
def auto_apply_from_recommended(
    limit: int = Query(
        ...,                # REQUIRED (no default)
        gt=0,               # must be > 0
        description="Number of top matched jobs to auto-apply"
    ),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    resume, recommended = get_recommended_jobs_internal(db, user)

    if not resume or not recommended:
        return {
            "status": False,
            "message": "No recommended jobs available"
        }

    # SORT BY BEST MATCH
    recommended = sorted(
        recommended,
        key=lambda x: x["match_score_percent"],
        reverse=True
    )

    # APPLY ONLY TOP N (USER INPUT)
    recommended = recommended[:limit]

    resume_path = get_local_path_from_url(resume.file_path)
    if not os.path.exists(resume_path):
        raise HTTPException(400, "Resume file missing on server")

    resume_text = extract_resume_text(resume.file_path) or ""

    applied = []
    skipped = []

    for item in recommended:
        job = item["job"]

        if not job.email:
            skipped.append({
                "job_id": job.id,
                "reason": "Email missing"
            })
            continue

        job_title = job.job_title_normalized or job.job_title_raw

        cover_letter = generate_ai_cover_letter(
            user_name=user.name,
            job_title=job_title,
            resume_text=resume_text,
            matched_skills=item.get("matched_skills", [])
        )

        if not cover_letter.lower().startswith("dear hiring manager"):
            cover_letter = f"Dear Hiring Manager,\n{cover_letter}"

        application = JobApplication(
            user_id=user.id,
            user_name=user.name,
            user_email=user.email,
            job_title=job_title,
            job_email=job.email,
            email_body=cover_letter,
            cv_filename=resume.file_name,
            match_score_percent=item["match_score_percent"]
        )

        db.add(application)
        db.commit()
        db.refresh(application)

        temp_path = create_temp_cv_copy(resume_path)

        background_tasks.add_task(
            send_application_email,
            job.email,
            user.name,
            user.email,
            job_title,
            cover_letter,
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
        "limit_used": limit,
        "total_applied": len(applied),
        "applied_jobs": applied,
        "skipped_jobs": skipped
    }






