from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import require_expert_user
from app.database import get_db
from app.models.knowledge import AgriKnowledgeRecord, PesticideProductRecord
from app.models.user import User
from app.schemas.knowledge import (
    KnowledgeApprovalRequest,
    KnowledgeRecordCreate,
    KnowledgeRecordUpdate,
    PesticideApprovalRequest,
)
from app.services.knowledge_service import ensure_initial_knowledge_seeded, is_record_outdated

router = APIRouter(prefix="/knowledge", tags=["Agricultural Knowledge Base & Expert Review"])


@router.get("/records")
def list_knowledge_records(
    crop_name: Optional[str] = Query(None),
    record_type: Optional[str] = Query(None),
    review_status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """List structured agricultural knowledge records with optional filters."""
    ensure_initial_knowledge_seeded(db)
    query = db.query(AgriKnowledgeRecord)

    if crop_name:
        query = query.filter(AgriKnowledgeRecord.crop_name.ilike(f"%{crop_name.strip()}%"))
    if record_type:
        query = query.filter(AgriKnowledgeRecord.record_type == record_type)
    if review_status:
        query = query.filter(AgriKnowledgeRecord.review_status == review_status)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (AgriKnowledgeRecord.common_name.ilike(term))
            | (AgriKnowledgeRecord.scientific_name.ilike(term))
            | (AgriKnowledgeRecord.crop_name.ilike(term))
        )

    records = query.order_by(AgriKnowledgeRecord.crop_name, AgriKnowledgeRecord.common_name).all()
    items = []
    for r in records:
        d = r.to_dict()
        d["is_outdated"] = is_record_outdated(r.verification_date) if r.review_status == "approved" else False
        items.append(d)
    return {"total": len(items), "items": items}


@router.post("/records", status_code=status.HTTP_201_CREATED)
def create_knowledge_record(
    payload: KnowledgeRecordCreate,
    current_user: User = Depends(require_expert_user),
    db: Session = Depends(get_db),
):
    """Create a new agricultural knowledge record (authorized experts only)."""
    record = AgriKnowledgeRecord(
        record_type=payload.record_type,
        crop_name=payload.crop_name.strip(),
        common_name=payload.common_name.strip(),
        scientific_name=payload.scientific_name.strip() if payload.scientific_name else None,
        local_names=payload.local_names,
        region_notes=payload.region_notes,
        symptoms=payload.symptoms,
        similar_conditions=payload.similar_conditions,
        affected_growth_stages=payload.affected_growth_stages,
        severity_indicators=payload.severity_indicators,
        verified_recommendations=payload.verified_recommendations,
        preventive_practices=payload.preventive_practices,
        reference_source=payload.reference_source.strip() if payload.reference_source else None,
        review_status="pending_review",
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record.to_dict()


@router.put("/records/{record_id}")
def update_knowledge_record(
    record_id: str,
    payload: KnowledgeRecordUpdate,
    current_user: User = Depends(require_expert_user),
    db: Session = Depends(get_db),
):
    """Edit an existing knowledge record (authorized experts only)."""
    record = db.query(AgriKnowledgeRecord).filter(AgriKnowledgeRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Knowledge record not found.")

    update_data = payload.model_dump(exclude_unset=True)
    if update_data.get("review_status") == "approved":
        ref = update_data.get("reference_source") or record.reference_source
        if not ref or not str(ref).strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot approve a knowledge record without a verified reference_source.",
            )
        record.verification_date = datetime.now(timezone.utc)
        record.expert_reviewer = current_user.full_name

    for key, val in update_data.items():
        setattr(record, key, val)

    db.commit()
    db.refresh(record)
    return record.to_dict()


@router.post("/records/{record_id}/approve")
def approve_knowledge_record(
    record_id: str,
    payload: KnowledgeApprovalRequest,
    current_user: User = Depends(require_expert_user),
    db: Session = Depends(get_db),
):
    """Approve an agricultural knowledge record with verified reference and timestamp."""
    record = db.query(AgriKnowledgeRecord).filter(AgriKnowledgeRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Knowledge record not found.")

    if not payload.reference_source or not payload.reference_source.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A verified reference_source is required for approval.",
        )

    record.reference_source = payload.reference_source.strip()
    record.expert_reviewer = (payload.expert_reviewer or current_user.full_name).strip()
    record.verification_date = datetime.now(timezone.utc)
    record.review_status = "approved"
    db.commit()
    db.refresh(record)
    return record.to_dict()


@router.get("/pesticides")
def list_pesticide_records(
    crop_name: Optional[str] = Query(None),
    review_status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """List pesticide product records and their verification status."""
    ensure_initial_knowledge_seeded(db)
    query = db.query(PesticideProductRecord)
    if crop_name:
        query = query.filter(PesticideProductRecord.crop_name.ilike(f"%{crop_name.strip()}%"))
    if review_status:
        query = query.filter(PesticideProductRecord.review_status == review_status)
    records = query.all()
    return {"total": len(records), "items": [r.to_dict() for r in records]}


@router.post("/pesticides/{product_id}/approve")
def approve_pesticide_record(
    product_id: str,
    payload: PesticideApprovalRequest,
    current_user: User = Depends(require_expert_user),
    db: Session = Depends(get_db),
):
    """Approve a registered pesticide product record (authorized experts only)."""
    product = db.query(PesticideProductRecord).filter(PesticideProductRecord.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Pesticide product record not found.")

    if not payload.reference_source or not payload.reference_source.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A verified reference_source is required to approve a pesticide record.",
        )

    product.reference_source = payload.reference_source.strip()
    if payload.registration_number:
        product.registration_number = payload.registration_number.strip()
    product.registration_verified = payload.registration_verified
    product.expert_reviewer = (payload.expert_reviewer or current_user.full_name).strip()
    product.verification_date = datetime.now(timezone.utc)
    product.review_status = "approved" if payload.registration_verified else "pending_review"
    db.commit()
    db.refresh(product)
    return product.to_dict()
