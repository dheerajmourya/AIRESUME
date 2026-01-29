from fastapi import FastAPI
from app.database import Base, engine
from app.models.user import User
from fastapi.staticfiles import StaticFiles
from app.auth.router import router as auth_router
from fastapi.middleware.cors import CORSMiddleware
# from app.jobs.router import router as jobs_router
from app.cv.router import router as cv_router
from app.ai.router import router as ai_router
from app.auth.admin_router import router as admin_router

from app.auth.user_routes import router as user_router
from app.auth.admin_profile_router import router as admin_profile_router
from app.routes.resume import router as resume_router
from app.routes.job import router as job_router
from app.routes.simple_post import router as simple_post_router
from app.routes.demo_auto_apply import router as auto_apply_router
# from app.routes import auto_apply
app = FastAPI(title="AI SaaS")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
# include routes
app.include_router(auth_router, prefix="/api/auth")

# auto create tables
Base.metadata.create_all(bind=engine)
# app.include_router(jobs_router)
# app.include_router(cv_router)
app.include_router(cv_router, prefix="/api")
# app.include_router(ai_router)
app.include_router(ai_router, prefix="/api")
app.include_router(resume_router,prefix="/api")
app.include_router(job_router,prefix="/api")
app.include_router(simple_post_router,prefix="/api")
app.include_router(auto_apply_router,prefix="/api")
app.include_router(admin_router)
app.include_router(user_router)
app.include_router(admin_profile_router)
# app.include_router(auto_apply.router)
# from app.gmail_auth import router as gmail_router

# app.include_router(gmail_router)

from app.routes.contact_routes import router as contact_router

app.include_router(contact_router)

from app.routes.gmailRequest import router as gmail_router


app.include_router(gmail_router)


Base.metadata.create_all(bind=engine)
