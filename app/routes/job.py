from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from openai import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.scrap import JobPost
# from app.auth.dependencies import get_current_user
from app.models.user import User
from sqlalchemy import or_
router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("/")
def get_all_jobs(
    db: Session = Depends(get_db),
    # current_user: User = Depends(get_current_user),  # ?? AUTH ADDED
    page: int = Query(1, ge=1),
    limit: int = Query(20, le=100)
):
    offset = (page - 1) * limit

    total = db.query(JobPost).count()

    jobs = (
        db.query(JobPost)
        .order_by(JobPost.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "status": True,
        # "user_id": current_user.id,  # ? optional (debug / frontend use)
        "page": page,
        "limit": limit,
        "total": total,
        "jobs": [
            {
                "id": j.id,
                "source": j.source,
                "country": j.country,

                "job_title": j.job_title_normalized,
                "job_category": j.job_category,
                "seniority": j.seniority,

                "city": j.city,
                "province": j.province,

                "email": j.email,
                "phone": j.phone,

                # ?? post_text from JSON
                "post_text": (
                    j.job_data.get("post_text")
                    if isinstance(j.job_data, dict)
                    else None
                ),

                "created_at": j.created_at,
            }
            for j in jobs
	    if j.job_title_normalized is not None or j.email is not None
        ]
    }


@router.get("/{job_id}")
def get_job_by_id(
    job_id: int,
    db: Session = Depends(get_db)
):
    job = db.query(JobPost).filter(JobPost.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return {
        "status": True,
        "job": {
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
            "created_at": job.created_at
        }
    }


from pydantic import BaseModel
from typing import Optional

class JobGlobalSearch(BaseModel):
    q: Optional[str] = None


@router.post("/search")
def global_search_jobs(
    payload: JobGlobalSearch,
    db: Session = Depends(get_db)
):
    query = db.query(JobPost)

    if payload.q:
        search = f"%{payload.q}%"

        query = query.filter(
            or_(
                JobPost.job_title_normalized.ilike(search),
                JobPost.job_category.ilike(search),
                JobPost.seniority.ilike(search),
                JobPost.city.ilike(search),
                JobPost.province.ilike(search)
            )
        )

    jobs = query.order_by(JobPost.created_at.desc()).all()
        # ? NO DATA CASE
    if not jobs:
        return {
            "status": False,
            "message": "No jobs found matching your search",
            "total": 0,
            "jobs": []
        }

    # ? DATA FOUND

    return {
        "status": True,
        "total": len(jobs),
        "jobs": [
            {
                "id": j.id,
                "source":j.source,
                "job_title": j.job_title_normalized,
                "category": j.job_category,
                "seniority": j.seniority,
                "city": j.city,
                "province": j.province,
                "email": j.email,
                "phone": j.phone,
                "created_at": j.created_at,
                "post_text": (
                    j.job_data.get("post_text")
                    if isinstance(j.job_data, dict)
                    else None
                )

                
                
            }
            for j in jobs
        ]
    }
