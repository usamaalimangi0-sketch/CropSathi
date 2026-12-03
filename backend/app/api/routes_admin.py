from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import require_expert_user
from app.database import get_db
from app.models.ecosystem import ExpertConsultation
from app.models.scan import ScanRecord
from app.models.user import User

router = APIRouter(prefix="/admin", tags=["Administrative Monitoring & Analytics"])


@router.get("/analytics")
def get_admin_analytics(
    current_user: User = Depends(require_expert_user),
    db: Session = Depends(get_db),
):
    """
    Return real database-backed operational analytics for administrators and
    verified agricultural leads. Does not fabricate business or AI cost figures.
    """
    registered_farmers = db.query(User).filter(User.role == "farmer").count()
    active_farmers = db.query(User).filter(User.role == "farmer", User.is_active == True).count()

    diagnosis_volume = db.query(ScanRecord).count()
    uncertain_count = (
        db.query(ScanRecord)
        .filter(ScanRecord.decision_outcome == "Uncertain")
        .count()
    )
    uncertain_pct = round((uncertain_count / diagnosis_volume) * 100, 2) if diagnosis_volume > 0 else 0.0

    crop_rows = (
        db.query(ScanRecord.crop_type, func.count(ScanRecord.id))
        .group_by(ScanRecord.crop_type)
        .all()
    )
    crop_distribution = {crop or "Unknown": count for crop, count in crop_rows}

    district_rows = (
        db.query(User.district, func.count(User.id))
        .filter(User.role == "farmer")
        .group_by(User.district)
        .all()
    )
    district_distribution = {dist or "Unspecified": count for dist, count in district_rows}

    consultations_total = db.query(ExpertConsultation).count()
    consultations_reviewed = (
        db.query(ExpertConsultation)
        .filter(ExpertConsultation.status == "reviewed")
        .count()
    )
    scans_reviewed = (
        db.query(ScanRecord)
        .filter(ScanRecord.expert_review_status == "reviewed")
        .count()
    )

    feedback_rows = (
        db.query(ScanRecord.farmer_feedback, func.count(ScanRecord.id))
        .filter(ScanRecord.farmer_feedback.isnot(None))
        .group_by(ScanRecord.farmer_feedback)
        .all()
    )
    farmer_feedback = {fb: count for fb, count in feedback_rows}

    return {
        "registered_farmers": registered_farmers,
        "active_farmers": active_farmers,
        "diagnosis_volume": diagnosis_volume,
        "crop_distribution": crop_distribution,
        "district_distribution": district_distribution,
        "uncertain_diagnosis_count": uncertain_count,
        "uncertain_diagnosis_pct": uncertain_pct,
        "expert_review_volume": {
            "consultations_total": consultations_total,
            "consultations_reviewed": consultations_reviewed,
            "scans_reviewed": scans_reviewed,
        },
        "farmer_feedback": farmer_feedback,
        "ai_cost_and_failures": {
            "status": "not_metered_in_db",
            "note": "External Gemini token billing and Sentry/provider error logs are tracked outside the application database.",
        },
    }
