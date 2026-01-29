from sqlalchemy import Column, Integer, String, Boolean, Text
from app.database import Base


class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"

    id = Column(Integer, primary_key=True, index=True)

    code = Column(String, unique=True, index=True)  # basic / mid / premium
    name = Column(String)
    price = Column(Integer)
    billing_cycle = Column(String, default="monthly")

    job_limit = Column(Integer, nullable=True)  # NULL = unlimited
    auto_apply = Column(Boolean, default=False)

    short_description = Column(String)
    features = Column(Text)  # JSON string

    is_active = Column(Boolean, default=True)
