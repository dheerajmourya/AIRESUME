from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.cv.models import CV, Experience, Education, Skill, Certification
from app.cv.schemas import CVRequest
from app.auth.router import get_current_user

router = APIRouter(prefix="/cv", tags=["CV Builder"])


@router.post("/save")
def save_cv(data: CVRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):

    # Delete old CV if exists
    db.query(CV).filter(CV.user_id == current_user.id).delete()

    cv = CV(
        user_id=current_user.id,
        full_name=data.full_name,
        job_title=data.job_title,
        phone=data.phone,
        email=data.email,
        location=data.location,
        summary=data.summary
    )

    db.add(cv)
    db.commit()
    db.refresh(cv)

    # Add Experiences
    for exp in data.experiences:
        db.add(Experience(
            cv_id=cv.id,
            job_title=exp.job_title,
            company=exp.company,
            start_date=exp.start_date,
            end_date=exp.end_date,
            description=exp.description
        ))

    # Add Education
    for ed in data.education:
        db.add(Education(
            cv_id=cv.id,
            school=ed.school,
            degree=ed.degree,
            start_year=ed.start_year,
            end_year=ed.end_year
        ))

    # ⭐ UPDATED — skills (string list → DB rows)
    for skill_name in data.skills:
        db.add(Skill(
            cv_id=cv.id,
            skill_name=skill_name
        ))

    # Add Certifications
    for cert in data.certifications:
        db.add(Certification(
            cv_id=cv.id,
            title=cert.title,
            issuer=cert.issuer
        ))

    db.commit()
    return {"status": True, "message": "CV saved successfully", "cv_id": cv.id}



@router.get("/get")
def get_cv(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cv = db.query(CV).filter(CV.user_id == current_user.id).first()

    if not cv:
        return {"status": False, "message": "No CV found"}

    return {
        "status": True,
        "cv": {
            "id": cv.id,
            "full_name": cv.full_name,
            "job_title": cv.job_title,
            "phone": cv.phone,
            "email": cv.email,
            "location": cv.location,
            "summary": cv.summary,
            "experiences": cv.experiences,
            "education": cv.education,

            # ⭐ UPDATED — return simple string list
            "skills": [s.skill_name for s in cv.skills],

            "certifications": cv.certifications
        }
    }
