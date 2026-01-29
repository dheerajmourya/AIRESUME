from fastapi import Form
from pydantic import BaseModel
from typing import Optional, Dict, Any
class SimplePostCreate(BaseModel):
    user_name: str
    job_title: str
    description: str

    @classmethod
    def as_form(
        cls,
        user_name: str = Form(...),
        job_title: str = Form(...),
        description: str = Form(...)
    ):
        return cls(
            user_name=user_name,
            job_title=job_title,
            description=description
        )
    


class JobPostCreate(BaseModel):
    source: Optional[str] = "facebook"
    country: Optional[str] = "South Africa"

    job_title_raw: Optional[str]
    job_title_normalized: Optional[str]
    job_category: Optional[str]
    seniority: Optional[str]

    city: Optional[str]
    province: Optional[str]

    email: Optional[str]
    phone: Optional[str]

    job_data: Optional[Dict[str, Any]]
    post_url: Optional[str]


class JobPostUpdate(BaseModel):
    source: Optional[str] = None
    country: Optional[str] = None

    job_title_raw: Optional[str] = None
    job_title_normalized: Optional[str] = None
    job_category: Optional[str] = None
    seniority: Optional[str] = None

    city: Optional[str] = None
    province: Optional[str] = None

    email: Optional[str] = None
    phone: Optional[str] = None

    job_data: Optional[Dict[str, Any]] = None
    post_url: Optional[str] = None