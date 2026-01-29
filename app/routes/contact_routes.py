from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.contact_schema import ContactCreate
from app.models.contact_message import ContactMessage

router = APIRouter(tags=["Contact"])


@router.post("/contact")
def send_contact_message(
    data: ContactCreate,
    db: Session = Depends(get_db)
):
    message = ContactMessage(
        name=data.name,
        email=data.email,
        message=data.message
    )

    db.add(message)
    db.commit()
    db.refresh(message)

    return {
        "status": True,
        "message": "Your message has been sent successfully"
    }
