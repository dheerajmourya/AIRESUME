import json
from fastapi import APIRouter, Depends, Form
from pydantic import BaseModel
from openai import OpenAI
from app.auth.dependencies import get_current_user
from app.config import settings
from app.models.user import User   # your .env loader

# --------------------------------
# OpenAI Client
# --------------------------------
client = OpenAI(api_key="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")

# --------------------------------
# Router
# --------------------------------
router = APIRouter(prefix="/ai", tags=["AI Generator"])

# --------------------------------
# Request Models
# --------------------------------
class KeywordRequest(BaseModel):
    role: str


class ExperienceRequest(BaseModel):
    text: str
    tone: str   # professional | confident | creative | friendly


class JobPostRequest(BaseModel):
    post_text: str


class ResponsibilityRequest(BaseModel):
    job_title: str
    experience_years: float

# --------------------------------
# API: Generate Resume Keywords
# --------------------------------
@router.post("/generate-keywords")
async def generate_keywords(req: KeywordRequest):
    prompt = f"""
    Generate 10 short ATS-friendly resume keywords for this role: {req.role}.
    Return ONLY comma-separated keywords (no bullet points, no extra text).
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return {
        "status": True,
        "keywords": response.choices[0].message.content.strip()
    }


# --------------------------------
# API: Rewrite Experience Based on Tone
# --------------------------------
@router.post("/generate-responsibilities")
async def generate_responsibilities(req: ResponsibilityRequest):
 
    # Auto seniority mapping
    if req.experience_years < 2:
        level = "Junior"
    elif req.experience_years < 5:
        level = "Mid-Level"
    else:
        level = "Senior"
 
    prompt = f"""
You are a real software engineer writing your own resume,
not an AI generating generic content.
 
Generate realistic, ATS-optimized job responsibilities
based on ACTUAL work someone with this role and experience
would have done in a real company.
 
Job Title: {req.job_title}
Experience Level: {level}
Years of Experience: {req.experience_years}
 
CRITICAL RULES:
- Do NOT try to cover everything
- Focus on only 3–4 core responsibility areas
- Avoid repeating common resume phrases
- Avoid always mentioning percentages or metrics
- Not every role mentors juniors or leads teams
- Not every role owns deployments or architecture
- Write what this person MOST LIKELY did day-to-day
 
WRITING STYLE:
- Mix short and medium-length bullets
- Some bullets can be technical, some operational
- Some bullets can describe support or maintenance work
- Sound like a real human describing past work
- Avoid buzzwords unless they fit naturally
 
TECH USAGE:
- Mention technologies ONLY if they are natural for the role
- Do not list frontend, backend, database in a fixed order
- Choose tools selectively, not mechanically
 
OUTPUT CONSTRAINTS:
- Return ONLY a valid JSON array
- 5–6 bullet points max
- No headings, no explanations, no repeated sentence patterns
 
Example format ONLY (do not imitate content):
[
  "Bullet point here",
  "Another bullet point here"
]
"""
 
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4
    )
 
    content = response.choices[0].message.content.strip()
 
    try:
        responsibilities = json.loads(content)
    except:
        return {
            "status": False,
            "error": "Invalid AI response",
            "raw": content
        }
 
    return {
        "status": True,
        "job_title": req.job_title,
        "experience_years": req.experience_years,
        "level": level,
        "responsibilities": responsibilities
    }
 


from pydantic import BaseModel

class CoverLetterSimpleRequest(BaseModel):
    user_name: str
    job_title: str
    description: str

@router.post("/cover-letter-preview")
async def cover_letter_preview(
    user_name: str = Form(...),
    job_title: str = Form(...),
    description: str = Form(...)
):
    prompt = f"""
Write a professional, human-like cover letter.

Applicant Name: {user_name}
Job Title: {job_title}

Job Description:
{description}

Rules:
- Natural human tone
- 3–4 short paragraphs
- Professional English
- No headings
- No emojis
- End politely
- Return ONLY cover letter text
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.5
    )

    return {
        "status": True,
        "cover_letter": response.choices[0].message.content.strip()
    }