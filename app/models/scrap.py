
from datetime import datetime

# =====================================================
# DATABASE SETUP (SQLITE: ai_saas.db)
# =====================================================
from sqlalchemy import (
    create_engine, Column, Integer, String,
    DateTime, JSON
)
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "sqlite:///ai_saas.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class JobPost(Base):
    __tablename__ = "job_posts"

    id = Column(Integer, primary_key=True, index=True)

    source = Column(String, default="facebook")
    country = Column(String, default="South Africa")

    # 🔥 AI-EXTRACTED JOB FIELDS
    job_title_raw = Column(String, nullable=True)
    job_title_normalized = Column(String, nullable=True)
    job_category = Column(String, nullable=True)
    seniority = Column(String, nullable=True)

    # 🔥 LOCATION (SEARCHABLE)
    city = Column(String, nullable=True)
    province = Column(String, nullable=True)

    # 🔥 CONTACT INFO
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)

    # 🔥 FULL BACKUP JSON
    job_data = Column(JSON)
    
    post_url = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


Base.metadata.create_all(bind=engine)
