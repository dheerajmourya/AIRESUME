from sqlalchemy import Column, Integer, String, Boolean
from app.database import Base

class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True)
    job_limit = Column(Integer)        # 20 / 150 / -1
    auto_apply_enabled = Column(Boolean)
