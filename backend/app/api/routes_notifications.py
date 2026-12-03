from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models.ecosystem import FarmerNotification
from app.models.user import User

router = APIRouter(prefix="/notifications", tags=["Farmer Notifications"])


@router.get("")
def list_my_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return real notifications belonging strictly to the authenticated farmer."""
    items = (
        db.query(FarmerNotification)
        .filter(FarmerNotification.user_id == current_user.id)
        .order_by(desc(FarmerNotification.created_at))
        .limit(50)
        .all()
    )
    unread_count = sum(1 for n in items if not n.is_read)
    return {
        "total": len(items),
        "unread_count": unread_count,
        "notification_consent": bool(current_user.notification_consent),
        "items": [n.to_dict() for n in items],
    }


@router.post("/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark a notification as read (owner only)."""
    notif = (
        db.query(FarmerNotification)
        .filter(
            FarmerNotification.id == notification_id,
            FarmerNotification.user_id == current_user.id,
        )
        .first()
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found.")

    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif.to_dict()
