from pydantic import BaseModel
from typing import Optional, List


class SubscriptionPlanCreate(BaseModel):
    code: str
    name: str
    price: int
    billing_cycle: Optional[str] = "monthly"

    job_limit: Optional[int] = None
    auto_apply: Optional[bool] = False

    short_description: str
    features: str  # JSON string


class SubscriptionPlanResponse(BaseModel):
    id: int
    code: str
    name: str
    price: int
    billing_cycle: str
    job_limit: Optional[int]
    auto_apply: bool
    short_description: str
    features: str
    is_active: bool
