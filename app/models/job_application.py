from sqlalchemy import Column, Integer, String, DateTime, ForeignKey,Float
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class JobApplication(Base):
    __tablename__ = "job_applications"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
     # ? ADD THESE
    user_name = Column(String, nullable=False)
    user_email = Column(String, nullable=False)


    job_email = Column(String, nullable=False)
    job_title = Column(String, nullable=False)
    email_body = Column(String, nullable=False)
    cv_filename = Column(String, nullable=False)
    match_score_percent = Column(Float, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User")
