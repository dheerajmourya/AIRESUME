from pydantic import BaseModel
from typing import List, Optional


class ExperienceSchema(BaseModel):
    id: Optional[int]
    job_title: str
    company: str
    start_date: str
    end_date: str
    description: str


class EducationSchema(BaseModel):
    id: Optional[int]
    school: str
    degree: str
    start_year: str
    end_year: str


class CertificationSchema(BaseModel):
    id: Optional[int]
    title: str
    issuer: str


class CVRequest(BaseModel):
    full_name: str
    job_title: str
    phone: str
    email: str
    location: str
    summary: str

    experiences: List[ExperienceSchema]
    education: List[EducationSchema]

    # ⭐ UPDATED — simple list of strings
    skills: List[str]

    certifications: List[CertificationSchema]
