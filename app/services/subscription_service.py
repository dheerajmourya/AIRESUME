from sqlalchemy.orm import Session
from app.models.subscription import Subscription
from app.models.user_subscription import UserSubscription

def can_user_apply(db: Session, user_id: int):
    result = (
        db.query(UserSubscription, Subscription)
        .join(Subscription, UserSubscription.subscription_id == Subscription.id)
        .filter(UserSubscription.user_id == user_id)
        .first()
    )

    if not result:
        return False, "No active subscription"

    user_sub, plan = result

    if plan.job_limit == -1:
        return True, "Unlimited"

    if user_sub.jobs_used >= plan.job_limit:
        return False, "Job limit reached"

    return True, "Allowed"


def increase_job_count(db: Session, user_id: int):
    user_sub = db.query(UserSubscription).filter_by(user_id=user_id).first()
    if user_sub:
        user_sub.jobs_used += 1
        db.commit()



from datetime import datetime, timedelta

def assign_basic_plan(db, user_id):
    basic = db.query(Subscription).filter_by(name="basic").first()

    user_sub = UserSubscription(
        user_id=user_id,
        subscription_id=basic.id,
        jobs_used=0,
        starts_at=datetime.utcnow(),
        ends_at=datetime.utcnow() + timedelta(days=30)
    )

    db.add(user_sub)
    db.commit()
