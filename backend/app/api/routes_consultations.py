from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_expert_user
from app.database import get_db
from app.models.ecosystem import CropFieldRecord, ExpertConsultation, FarmerNotification
from app.models.scan import ScanRecord
from app.models.user import User
from app.schemas.ecosystem import ConsultationCreate, ConsultationReviewRequest

router = APIRouter(prefix="/consultations", tags=["Expert Consultations"])


@router.get("/experts")
def list_verified_experts(db: Session = Depends(get_db)):
    """
    List ONLY verified, authorized agricultural experts.
    Never returns unverified or fabricated expert profiles.
    """
    experts = (
        db.query(User)
        .filter(
            User.is_active == True,
            User.is_verified_expert == True,
            User.role.in_(["agronomist", "admin"]),
        )
        .all()
    )
    return {
        "total": len(experts),
        "items": [
            {
                "id": e.id,
                "full_name": e.full_name,
                "district": e.district,
                "role": e.role,
                "is_verified_expert": True,
            }
            for e in experts
        ],
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_consultation(
    payload: ConsultationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit an uncertain diagnosis or crop issue for expert review."""
    attached_img = payload.attached_image_data
    ai_obs = payload.ai_observations

    if payload.scan_id:
        scan = db.query(ScanRecord).filter(ScanRecord.id == payload.scan_id).first()
        if not scan or (scan.user_id and scan.user_id != current_user.id):
            raise HTTPException(status_code=404, detail="Scan record not found or access denied.")
        if not attached_img:
            attached_img = scan.image_data
        if not ai_obs:
            ai_obs = scan.analysis_summary

    if payload.crop_field_id:
        field_rec = db.query(CropFieldRecord).filter(
            CropFieldRecord.id == payload.crop_field_id,
            CropFieldRecord.user_id == current_user.id,
        ).first()
        if not field_rec:
            raise HTTPException(status_code=404, detail="Crop field record not found or access denied.")

    if payload.assigned_expert_id:
        expert = (
            db.query(User)
            .filter(
                User.id == payload.assigned_expert_id,
                User.is_active == True,
                User.is_verified_expert == True,
                User.role.in_(["agronomist", "admin"]),
            )
            .first()
        )
        if not expert:
            raise HTTPException(status_code=400, detail="Assigned user is not a verified agricultural expert.")

    consultation = ExpertConsultation(
        farmer_id=current_user.id,
        scan_id=payload.scan_id,
        crop_field_id=payload.crop_field_id,
        assigned_expert_id=payload.assigned_expert_id,
        crop_name=payload.crop_name.strip(),
        description=payload.description.strip(),
        attached_image_data=attached_img,
        ai_observations=ai_obs,
        status="submitted",
    )
    db.add(consultation)
    db.commit()
    db.refresh(consultation)
    return consultation.to_dict()


@router.get("")
def list_consultations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Farmers see ONLY their own consultations.
    Verified experts see assigned or open consultations.
    """
    is_expert = (current_user.role or "").lower() in ("agronomist", "admin") and bool(current_user.is_verified_expert)
    if is_expert:
        items = (
            db.query(ExpertConsultation)
            .filter(
                (ExpertConsultation.assigned_expert_id == current_user.id)
                | (ExpertConsultation.assigned_expert_id.is_(None))
            )
            .order_by(desc(ExpertConsultation.created_at))
            .all()
        )
    else:
        items = (
            db.query(ExpertConsultation)
            .filter(ExpertConsultation.farmer_id == current_user.id)
            .order_by(desc(ExpertConsultation.created_at))
            .all()
        )
    return {"total": len(items), "items": [c.to_dict() for c in items]}


@router.get("/{consultation_id}")
def get_consultation_detail(
    consultation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve a consultation if the user is the owning farmer or a verified expert."""
    consultation = db.query(ExpertConsultation).filter(ExpertConsultation.id == consultation_id).first()
    if not consultation:
        raise HTTPException(status_code=404, detail="Consultation not found.")

    is_expert = (current_user.role or "").lower() in ("agronomist", "admin") and bool(current_user.is_verified_expert)
    if consultation.farmer_id != current_user.id and not is_expert:
        raise HTTPException(status_code=403, detail="Access denied.")

    return consultation.to_dict()


@router.post("/{consultation_id}/review")
def review_consultation(
    consultation_id: str,
    payload: ConsultationReviewRequest,
    current_user: User = Depends(require_expert_user),
    db: Session = Depends(get_db),
):
    """Authorized expert reviews case, submits correction & recommendations, and notifies farmer."""
    consultation = db.query(ExpertConsultation).filter(ExpertConsultation.id == consultation_id).first()
    if not consultation:
        raise HTTPException(status_code=404, detail="Consultation not found.")

    consultation.assigned_expert_id = current_user.id
    consultation.expert_correction = payload.expert_correction.strip()
    consultation.expert_recommendations = payload.expert_recommendations
    consultation.status = payload.status
    consultation.reviewed_by_name = current_user.full_name
    if payload.status == "reviewed":
        consultation.reviewed_at = datetime.now(timezone.utc)

    # Update linked scan if present
    if consultation.scan_id and payload.status == "reviewed":
        scan = db.query(ScanRecord).filter(ScanRecord.id == consultation.scan_id).first()
        if scan:
            scan.expert_review_status = "reviewed"
            scan.expert_review_needed = False
            scan.decision_outcome = "Expert Reviewed"

    # Notify owning farmer if they have notification_consent enabled
    farmer = db.query(User).filter(User.id == consultation.farmer_id).first()
    if farmer and farmer.notification_consent:
        db.add(
            FarmerNotification(
                user_id=farmer.id,
                notification_type="expert_response",
                title=f"Expert Review Complete ({consultation.crop_name})",
                message=f"{current_user.full_name} reviewed your case: {consultation.expert_correction[:140]}",
                related_entity_id=consultation.id,
            )
        )

    db.commit()
    db.refresh(consultation)
    return consultation.to_dict()
