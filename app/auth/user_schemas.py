from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    contact: Optional[str]
    country_code: Optional[str]
    location: Optional[str]
    address: Optional[str]
    is_verified: bool
    is_blocked: bool
    is_deleted: bool
    created_at: Optional[datetime] = None

    class Config:
        orm_mode = True
