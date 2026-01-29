from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.auth.user_schemas import UserResponse
from app.database import get_db
from app.models.user import User
from app.auth.admin_dependencies import get_current_admin
from app.models.job_application import JobApplication
from app.schemas.simple_post import JobPostCreate,JobPostUpdate
from app.models.scrap import JobPost
from app.models.subscription_plan import SubscriptionPlan
from app.models.contact_message import ContactMessage
from app.schemas.subscription_plan_schema import (
    SubscriptionPlanCreate,
    SubscriptionPlanResponse
)

router = APIRouter(
    prefix="/admin",
    tags=["Admin"]
)

# @router.get("/users", response_model=List[UserResponse])
# def get_all_users(
#     db: Session = Depends(get_db),
#     admin = Depends(get_current_admin)   # 🔐 ADMIN AUTH
# ):
#     users = db.query(User).filter(User.is_deleted == False).all()
#     return users


@router.get("/users")
def get_all_users(
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin)
):
    users = db.query(User).all()

    return {
        "status": True,
        "total": len(users),
        "users": [
            {
                "id": u.id,
                "name": u.name,
                "email": u.email,
                "contact": u.contact,
                "location": u.location,
                "is_verified": u.is_verified,

                # ?? THIS IS THE KEY
                "is_deleted": u.is_deleted,   # true / false

                "created_at": u.created_at
            }
            for u in users
        ]
    }


@router.get("/users/{user_id}")
def get_user_detail(
    user_id: int,
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin)  # 🔐 Admin token required
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "status": True,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "contact": user.contact,
            "country_code": user.country_code,
            "location": user.location,
            "address": user.address,
            "is_verified": user.is_verified,
            "is_blocked": user.is_blocked,
            "is_deleted": user.is_deleted,
            "deleted_at": user.deleted_at,
            "otp_attempts": user.otp_attempts
        }
    }




@router.delete("/{user_id}")
def soft_delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.is_deleted:
        return {"status": False, "message": "User already deleted"}

    user.is_deleted = True
    user.deleted_at = datetime.utcnow()

    db.commit()

    return {
        "status": True,
        "message": "User soft deleted successfully",
        "user_id": user.id
    }



@router.put("/{user_id}/restore")
def restore_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.is_deleted:
        return {"status": False, "message": "User is already active"}

    user.is_deleted = False
    user.deleted_at = None

    db.commit()

    return {
        "status": True,
        "message": "User restored successfully",
        "user_id": user.id
    }


@router.get("/users/{user_id}/job-applications")
def get_user_job_applications(
    user_id: int,
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)   # ?? Admin only
):
    # ?? Check user exists
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # ?? Fetch job applications
    applications = (
        db.query(JobApplication)
        .filter(JobApplication.user_id == user_id)
        .order_by(JobApplication.created_at.desc())
        .all()
    )

    return {
        "status": True,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        },
        "total_applications": len(applications),
        "applications": [
            {
                "application_id": app.id,
                "job_title": app.job_title,
                "job_email": app.job_email,
                "user_name": app.user_name,
                "user_email": app.user_email,
                "match_score_percent": app.match_score_percent,
                "cv_filename": app.cv_filename,
                "email_body": app.email_body,
                "applied_at": app.created_at
            }
            for app in applications
        ]
    }



@router.post("/job-posts")
def create_job_post(
    data: JobPostCreate,
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)   # ?? Admin only
):
    # ?? Check duplicate post_url
    existing = db.query(JobPost).filter(
        JobPost.post_url == data.post_url
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Job post with this URL already exists"
        )

    job_post = JobPost(
        source=data.source,
        country=data.country,
        job_title_raw=data.job_title_raw,
        job_title_normalized=data.job_title_normalized,
        job_category=data.job_category,
        seniority=data.seniority,
        city=data.city,
        province=data.province,
        email=data.email,
        phone=data.phone,
        job_data=data.job_data,
        post_url=data.post_url
    )

    db.add(job_post)
    db.commit()
    db.refresh(job_post)

    return {
        "status": True,
        "message": "Job post created successfully",
        "job_post_id": job_post.id
    }



@router.patch("/job-posts/{job_post_id}")
def patch_job_post(
    job_post_id: int,
    data: JobPostUpdate,
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    job_post = db.query(JobPost).filter(
        JobPost.id == job_post_id
    ).first()

    if not job_post:
        raise HTTPException(status_code=404, detail="Job post not found")

    # ?? Duplicate post_url protection
    if data.post_url is not None:
        existing = db.query(JobPost).filter(
            JobPost.post_url == data.post_url,
            JobPost.id != job_post_id
        ).first()
        if existing:
            raise HTTPException(
                status_code=400,
                detail="Another job post with this URL already exists"
            )

    # ?? PATCH: update only sent fields
    update_data = data.model_dump(exclude_unset=True)

    if not update_data:
        return {
            "status": False,
            "message": "No fields provided for update"
        }

    for field, value in update_data.items():
        setattr(job_post, field, value)

    db.commit()
    db.refresh(job_post)

    return {
        "status": True,
        "message": "Job post updated successfully",
        "job_post_id": job_post.id
    }



@router.delete("/job-posts/{job_post_id}")
def delete_job_post(
    job_post_id: int,
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    job_post = db.query(JobPost).filter(
        JobPost.id == job_post_id
    ).first()

    if not job_post:
        raise HTTPException(status_code=404, detail="Job post not found")

    db.delete(job_post)
    db.commit()

    return {
        "status": True,
        "message": "Job post deleted successfully",
        "job_post_id": job_post_id
    }



@router.post("/createsubscriptionplan")
def create_subscription_plan(
    data: SubscriptionPlanCreate,
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    existing = db.query(SubscriptionPlan).filter(
        SubscriptionPlan.code == data.code
    ).first()

    if existing:
        return {
            "status": False,
            "message": "Subscription plan with this code already exists"
        }

    plan = SubscriptionPlan(
        code=data.code,
        name=data.name,
        price=data.price,
        billing_cycle=data.billing_cycle,
        job_limit=data.job_limit,
        auto_apply=data.auto_apply,
        short_description=data.short_description,
        features=data.features
    )

    db.add(plan)
    db.commit()
    db.refresh(plan)

    return {
        "status": True,
        "message": "Subscription plan created successfully",
        "data": {
            "id": plan.id,
            "code": plan.code,
            "name": plan.name,
            "price": plan.price,
            "billing_cycle": plan.billing_cycle,
            "job_limit": plan.job_limit,
            "auto_apply": plan.auto_apply,
            "is_active": plan.is_active
        }
    }


@router.get("/subscriptionPlan")
def get_all_subscription_plans(
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    plans = db.query(SubscriptionPlan).filter(
        SubscriptionPlan.is_active == True
    ).all()

    if not plans:
        return {
            "status": False,
            "message": "No active subscription plans found",
            "total": 0,
            "data": []
        }

    return {
        "status": True,
        "message": "Active subscription plans fetched successfully",
        "total": len(plans),
        "data": [
            {
                "id": plan.id,
                "code": plan.code,
                "name": plan.name,
                "price": plan.price,
                "billing_cycle": plan.billing_cycle,
                "job_limit": plan.job_limit,
                "auto_apply": plan.auto_apply,
                "short_description": plan.short_description,
                "features": plan.features,
                "is_active": plan.is_active
            }
            for plan in plans
        ]
    }



@router.delete("/subscriptionPlan/{plan_id}")
def delete_subscription_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    plan = db.query(SubscriptionPlan).filter(
        SubscriptionPlan.id == plan_id
    ).first()

    if not plan:
        return {
            "status": False,
            "message": "Subscription plan not found"
        }

    if not plan.is_active:
        return {
            "status": False,
            "message": "Subscription plan already deleted"
        }

    plan.is_active = False
    db.commit()

    return {
        "status": True,
        "message": "Subscription plan deleted successfully",
        "plan_id": plan.id
    }


@router.get("/contact-messages")
def get_all_contact_messages(
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    messages = (
        db.query(ContactMessage)
        .order_by(ContactMessage.created_at.desc())
        .all()
    )

    if not messages:
        return {
            "status": False,
            "message": "No contact messages found",
            "total": 0,
            "data": []
        }

    return {
        "status": True,
        "message": "Contact messages fetched successfully",
        "total": len(messages),
        "data": [
            {
                "id": msg.id,
                "name": msg.name,
                "email": msg.email,
                "message": msg.message,
                "created_at": msg.created_at
            }
            for msg in messages
        ]
    }


