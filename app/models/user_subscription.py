from sqlalchemy import Column, Integer, DateTime
from app.database import Base
from datetime import datetime

#class UserSubscription(Base):
 #   __tablename__ = "user_subscriptions"

#    id = Column(Integer, primary_key=True)
#    user_id = Column(Integer)
#    subscription_id = Column(Integer)
#    jobs_used = Column(Integer, default=0)
#    starts_at = Column(DateTime, default=datetime.utcnow)
#    ends_at = Column(DateTime)




class UserSubscription(Base):
    __tablename__ = "user_subscriptions"

    id = Column(Integer, primary_key=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    plan_id = Column(Integer, ForeignKey("subscription_plans.id"), nullable=True)

    # SNAPSHOT
    plan_code = Column(String)
    plan_name = Column(String)
    price = Column(Integer)
    job_limit = Column(Integer, nullable=True)
    auto_apply = Column(Boolean, default=False)

    start_date = Column(DateTime, default=datetime.utcnow)
    end_date = Column(DateTime, nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
