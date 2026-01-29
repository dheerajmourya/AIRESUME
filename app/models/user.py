from sqlalchemy import Column, Integer, String,Boolean,DateTime
from app.database import Base
from datetime import datetime

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password = Column(String, nullable=False)
    # New optional fields
    contact = Column(String, nullable=True)
    country_code = Column(String, nullable=True)
    location = Column(String, nullable=True)
    address = Column(String, nullable=True)   # OPTIONAL FIELD
    otp = Column(String, nullable=True)
    is_verified = Column(Boolean, default=False)
    otp_expiry = Column(DateTime, nullable=True)
    last_otp_sent_time = Column(DateTime, nullable=True)
    otp_attempts = Column(Integer, default=0)          # wrong attempts count
    is_blocked = Column(Boolean, default=False) 
    reset_otp = Column(String, nullable=True)
    reset_otp_expiry = Column(DateTime, nullable=True)
    reset_attempts = Column(Integer, default=0)
    is_deleted = Column(Boolean, default=False)
    deleted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


