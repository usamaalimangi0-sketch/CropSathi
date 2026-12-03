from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models.ecosystem import CropFieldRecord, ExpertConsultation, Farm, FarmerNotification
from app.models.scan import ScanRecord
from app.models.user import User
from app.schemas.ecosystem import CropFieldCreate, CropFieldUpdate, FarmCreate, FarmerProfileUpdate

router = APIRouter(prefix="/farmer", tags=["Farmer Profiles & Farm Records"])


@router.get("/profile")
def get_farmer_profile(current_user: User = Depends(get_current_user)):
    """Return the authenticated farmer's profile and consent settings."""
    return current_user.to_dict()


@router.put("/profile")
def update_farmer_profile(
    payload: FarmerProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update farmer profile fields while respecting location and notification consent."""
    data = payload.model_dump(exclude_unset=True)
    for field in ("full_name", "district", "village", "farm_size_acres", "preferred_language", "notification_consent"):
        if field in data and data[field] is not None:
            val = data[field].strip() if isinstance(data[field], str) else data[field]
            setattr(current_user, field, val)

    if "location_consent" in data and data["location_consent"] is not None:
        current_user.location_consent = data["location_consent"]
        if not current_user.location_consent:
            current_user.farm_latitude = None
            current_user.farm_longitude = None

    if current_user.location_consent:
        if "farm_latitude" in data:
            current_user.farm_latitude = data["farm_latitude"]
        if "farm_longitude" in data:
            current_user.farm_longitude = data["farm_longitude"]

    db.commit()
    db.refresh(current_user)
    return current_user.to_dict()


@router.get("/farms")
def list_farmer_farms(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List farms belonging strictly to the authenticated farmer."""
    farms = db.query(Farm).filter(Farm.user_id == current_user.id).order_by(desc(Farm.created_at)).all()
    return {"total": len(farms), "items": [f.to_dict() for f in farms]}


@router.post("/farms", status_code=status.HTTP_201_CREATED)
def create_farmer_farm(
    payload: FarmCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a farm record owned by the authenticated farmer."""
    farm = Farm(
        user_id=current_user.id,
        name=payload.name.strip(),
        district=payload.district.strip(),
        village=payload.village.strip() if payload.village else None,
        total_area_acres=payload.total_area_acres,
    )
    db.add(farm)
    db.commit()
    db.refresh(farm)
    return farm.to_dict()


@router.get("/crops")
def list_crop_field_records(
    crop_name: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List crop & field records belonging strictly to the authenticated farmer."""
    query = db.query(CropFieldRecord).filter(CropFieldRecord.user_id == current_user.id)
    if crop_name:
        query = query.filter(CropFieldRecord.crop_name.ilike(f"%{crop_name.strip()}%"))
    items = query.order_by(desc(CropFieldRecord.created_at)).all()
    return {"total": len(items), "items": [r.to_dict() for r in items]}


@router.post("/crops", status_code=status.HTTP_201_CREATED)
def create_crop_field_record(
    payload: CropFieldCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a crop/field record for the authenticated farmer (supports multiple crops and fields)."""
    if payload.farm_id:
        farm = db.query(Farm).filter(Farm.id == payload.farm_id, Farm.user_id == current_user.id).first()
        if not farm:
            raise HTTPException(status_code=404, detail="Farm not found or access denied.")

    record = CropFieldRecord(
        user_id=current_user.id,
        farm_id=payload.farm_id,
        field_name=payload.field_name.strip(),
        crop_name=payload.crop_name.strip(),
        cultivation_area_acres=payload.cultivation_area_acres,
        sowing_date=payload.sowing_date,
        growth_stage=payload.growth_stage,
        irrigation_records=payload.irrigation_records,
        fertilizer_records=payload.fertilizer_records,
        previous_issues=payload.previous_issues,
    )
    db.add(record)
    if current_user.notification_consent:
        db.add(
            FarmerNotification(
                user_id=current_user.id,
                notification_type="crop_update",
                title=f"Crop Record Added: {record.crop_name}",
                message=f"Field '{record.field_name}' registered for {record.crop_name}.",
                related_entity_id=record.id,
            )
        )
    db.commit()
    db.refresh(record)
    return record.to_dict()


@router.put("/crops/{record_id}")
def update_crop_field_record(
    record_id: str,
    payload: CropFieldUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update growth stage or append irrigation/fertilizer/issue logs (owner only)."""
    record = db.query(CropFieldRecord).filter(
        CropFieldRecord.id == record_id,
        CropFieldRecord.user_id == current_user.id,
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Crop field record not found or access denied.")

    if payload.growth_stage:
        record.growth_stage = payload.growth_stage.strip()
    if payload.new_irrigation_record:
        irr = list(record.irrigation_records or [])
        irr.append(payload.new_irrigation_record)
        record.irrigation_records = irr
    if payload.new_fertilizer_record:
        fert = list(record.fertilizer_records or [])
        fert.append(payload.new_fertilizer_record)
        record.fertilizer_records = fert
    if payload.new_issue_note:
        issues = list(record.previous_issues or [])
        issues.append(payload.new_issue_note.strip())
        record.previous_issues = issues

    db.commit()
    db.refresh(record)
    return record.to_dict()


@router.get("/timeline")
def get_crop_health_timeline(
    crop: Optional[str] = Query(None, description="Filter timeline by crop name for comparison"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Return the farmer's chronological crop health timeline combining their own
    diagnoses, images, symptoms, recommendations, follow-up feedback, and expert reviews.
    """
    scan_q = db.query(ScanRecord).filter(ScanRecord.user_id == current_user.id)
    cons_q = db.query(ExpertConsultation).filter(ExpertConsultation.farmer_id == current_user.id)
    if crop:
        scan_q = scan_q.filter(ScanRecord.crop_type.ilike(f"%{crop.strip()}%"))
        cons_q = cons_q.filter(ExpertConsultation.crop_name.ilike(f"%{crop.strip()}%"))

    scans = scan_q.order_by(desc(ScanRecord.created_at)).limit(50).all()
    consultations = cons_q.order_by(desc(ExpertConsultation.created_at)).limit(50).all()

    timeline = []
    for s in scans:
        timeline.append({
            "entry_type": "diagnosis",
            "id": s.id,
            "crop": s.crop_type,
            "condition": s.diagnosis_name,
            "plant_status": s.plant_status,
            "decision_outcome": s.decision_outcome,
            "symptoms": s.symptoms or [],
            "recommendations": s.recommended_actions or [],
            "follow_up_feedback": s.farmer_feedback,
            "follow_up_note": s.farmer_feedback_note,
            "expert_review_status": s.expert_review_status,
            "image_data": s.image_data,
            "timestamp": s.created_at.isoformat() if s.created_at else None,
        })

    for c in consultations:
        timeline.append({
            "entry_type": "expert_consultation",
            "id": c.id,
            "crop": c.crop_name,
            "condition": c.expert_correction or "Expert Review Request",
            "status": c.status,
            "description": c.description,
            "recommendations": c.expert_recommendations or [],
            "reviewed_by_name": c.reviewed_by_name,
            "image_data": c.attached_image_data,
            "timestamp": (c.reviewed_at or c.created_at).isoformat() if (c.reviewed_at or c.created_at) else None,
        })

    timeline.sort(key=lambda item: item.get("timestamp") or "", reverse=True)
    return {"total": len(timeline), "items": timeline}
