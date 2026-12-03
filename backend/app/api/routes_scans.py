from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database import get_db
from app.models.scan import ScanRecord
from app.models.user import User
from app.core.security import get_current_user_optional
from app.schemas.diagnosis import (
    ScanListResponse,
    ScanListItem,
    CropDiagnosisResponse,
    DiagnosisInfo,
    ScanFeedbackRequest,
    ScanFeedbackResponse,
)

router = APIRouter(prefix="/scans", tags=["Scan History"])


@router.get("", response_model=ScanListResponse)
def list_scans(
    crop: Optional[str] = Query(None, description="Filter by crop name"),
    search: Optional[str] = Query(None, description="Search term for diagnosis or crop"),
    plant_status: Optional[str] = Query(None, description="Filter by status: healthy, possibly_diseased, unclear"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    """Retrieve saved scans with optional search and filters."""
    query = db.query(ScanRecord)

    if current_user:
        query = query.filter(ScanRecord.user_id == current_user.id)
    else:
        query = query.filter(ScanRecord.user_id.is_(None))

    if crop:
        query = query.filter(ScanRecord.crop_type.ilike(f"%{crop}%"))
    if plant_status:
        query = query.filter(ScanRecord.plant_status == plant_status)
    if search:
        query = query.filter(
            (ScanRecord.crop_type.ilike(f"%{search}%"))
            | (ScanRecord.diagnosis_name.ilike(f"%{search}%"))
            | (ScanRecord.analysis_summary.ilike(f"%{search}%"))
        )

    total = query.count()
    records = query.order_by(desc(ScanRecord.created_at)).offset(offset).limit(limit).all()

    items = [
        ScanListItem(
            id=r.id,
            crop=r.crop_type,
            plant_status=r.plant_status,
            diagnosis_name=r.diagnosis_name,
            confidence=r.confidence,
            confidence_level=r.confidence_level,
            decision_outcome=r.decision_outcome,
            expert_review_needed=r.expert_review_needed,
            expert_review_status=r.expert_review_status,
            farmer_feedback=r.farmer_feedback,
            analysis_summary=r.analysis_summary,
            urgency=r.urgency,
            created_at=r.created_at.isoformat() if r.created_at else None,
            image_data=r.image_data,
        )
        for r in records
    ]

    return ScanListResponse(total=total, items=items)


@router.get("/{scan_id}", response_model=CropDiagnosisResponse)
def get_scan_detail(
    scan_id: str,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    """Retrieve full details of a specific scan by ID (owner or verified expert for user-owned scans)."""
    record = db.query(ScanRecord).filter(ScanRecord.id == scan_id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scan record with ID '{scan_id}' not found.",
        )

    if record.user_id:
        is_expert = bool(
            current_user
            and (current_user.role or "").lower() in ("agronomist", "admin")
            and current_user.is_verified_expert
        )
        if not current_user or (record.user_id != current_user.id and not is_expert):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this scan record.",
            )

    return CropDiagnosisResponse(
        id=record.id,
        crop=record.crop_type,
        image_quality="good",
        plant_status=record.plant_status,
        diagnosis=DiagnosisInfo(
            name=record.diagnosis_name or "Healthy / Unspecified",
            confidence=record.confidence,
            reasoning_summary=record.analysis_summary or "",
        ),
        symptoms=record.symptoms or [],
        possible_causes=record.possible_causes or [],
        alternative_causes=record.alternative_causes or [],
        recommended_actions=record.recommended_actions or [],
        prevention=record.prevention or [],
        urgency=record.urgency,
        confidence_level=record.confidence_level or "moderate",
        decision_outcome=record.decision_outcome or "AI Guidance",
        expert_review_needed=bool(record.expert_review_needed),
        expert_review_status=record.expert_review_status or "not_required",
        additional_info_needed=record.additional_info_needed or [],
        context_used=record.context_metadata,
        farmer_feedback=record.farmer_feedback,
        farmer_feedback_note=record.farmer_feedback_note,
        knowledge_verified=bool(record.knowledge_verified),
        knowledge_status=record.knowledge_status or "ai_generated_unverified",
        verified_references=record.verified_references or [],
        language=record.language or "en",
        image_data=record.image_data,
        created_at=record.created_at.isoformat() if record.created_at else None,
    )


@router.post("/{scan_id}/feedback", response_model=ScanFeedbackResponse)
def submit_scan_feedback(
    scan_id: str,
    payload: ScanFeedbackRequest,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    """
    Allow farmers or authorized extension workers to report an incorrect diagnosis
    or confirm accuracy. Only verified experts may mark a scan 'reviewed'.
    """
    record = db.query(ScanRecord).filter(ScanRecord.id == scan_id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scan record with ID '{scan_id}' not found.",
        )

    is_expert = bool(
        current_user
        and (current_user.role or "").lower() in ("agronomist", "admin")
        and current_user.is_verified_expert
    )

    if record.user_id:
        if not current_user or (record.user_id != current_user.id and not is_expert):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: you may only submit feedback on your own scan records.",
            )

    if payload.expert_review_status == "reviewed" and not is_expert:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only verified agricultural experts may mark a scan as reviewed.",
        )

    record.farmer_feedback = payload.feedback
    record.farmer_feedback_note = payload.note.strip() if payload.note else None
    record.feedback_submitted_at = datetime.now(timezone.utc)

    if payload.expert_review_status:
        record.expert_review_status = payload.expert_review_status
        if payload.expert_review_status == "reviewed":
            record.decision_outcome = "Expert Reviewed"
            record.expert_review_needed = False
    elif payload.feedback == "incorrect":
        record.expert_review_needed = True
        record.expert_review_status = "pending_review"
        record.decision_outcome = "Uncertain"

    db.commit()
    db.refresh(record)

    return ScanFeedbackResponse(
        success=True,
        scan_id=record.id,
        farmer_feedback=record.farmer_feedback,
        farmer_feedback_note=record.farmer_feedback_note,
        expert_review_status=record.expert_review_status,
        decision_outcome=record.decision_outcome,
        message="Thank you! Your feedback has been recorded for agronomic review and model improvement.",
    )


@router.delete("/{scan_id}", status_code=status.HTTP_200_OK)
def delete_scan(
    scan_id: str,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    """Safely delete a saved scan record (enforces ownership for authenticated scans)."""
    record = db.query(ScanRecord).filter(ScanRecord.id == scan_id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scan record with ID '{scan_id}' not found.",
        )

    if record.user_id and (not current_user or record.user_id != current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you may only delete your own scan records.",
        )

    db.delete(record)
    db.commit()
    return {"message": "Scan deleted successfully", "id": scan_id}
