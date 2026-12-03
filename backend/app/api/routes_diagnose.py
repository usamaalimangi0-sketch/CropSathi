from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.scan import ScanRecord
from app.models.user import User
from app.core.security import get_current_user_optional
from app.schemas.diagnosis import CropDiagnosisResponse, DiagnosisContext, DiagnosisInfo
from app.services.image_service import validate_and_assess_image
from app.services.gemini_service import gemini_service
from app.services.knowledge_service import retrieve_relevant_records, build_verified_references_payload
from app.core.config import settings
from app.core.logging import logger
from app.core.rate_limit import enforce_rate_limit

router = APIRouter(tags=["Crop Diagnosis"])


@router.post(
    "/diagnose",
    response_model=CropDiagnosisResponse,
    dependencies=[Depends(enforce_rate_limit("diagnose", settings.RATE_LIMIT_DIAGNOSE_MAX, settings.RATE_LIMIT_WINDOW_SECONDS))],
)
async def diagnose_crop_image(
    file: UploadFile = File(..., description="Crop leaf photograph (JPEG, PNG, WebP up to 8MB)"),
    crop: Optional[str] = Form(None, description="Optional user-selected crop (e.g. Cotton, Wheat, Rice)"),
    symptoms: Optional[str] = Form(None, description="Optional observed symptoms"),
    language: str = Form("en", description="Preferred response language: en, ur, or sd"),
    district: Optional[str] = Form(None, description="Optional farming district"),
    crop_age: Optional[str] = Form(None, description="Optional approximate crop age"),
    growth_stage: Optional[str] = Form(None, description="Optional growth stage"),
    affected_part: Optional[str] = Form(None, description="Optional affected plant part"),
    symptoms_duration: Optional[str] = Form(None, description="Optional duration of symptoms"),
    is_spreading: Optional[str] = Form(None, description="Optional spreading indicator (yes/no/unknown)"),
    recent_weather_irrigation: Optional[str] = Form(None, description="Optional recent irrigation or weather notes"),
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    """
    Accepts an uploaded crop leaf photo and optional field context, validates image
    integrity and visual suitability, analyzes it using Google Gemini Vision AI,
    persists the diagnosis to the database, and returns structured agricultural advice.
    """
    # Read upload contents safely
    try:
        file_bytes = await file.read()
    except Exception as e:
        logger.error(f"Failed to read uploaded file: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to read uploaded file.",
        )

    # 0. Freemium Quota Enforcement
    if current_user and not current_user.is_pro():
        used = current_user.scans_used_this_month or 0
        limit = current_user.monthly_scan_limit or 3
        if used >= limit:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail="You have reached your 3 free crop scans for this month. Please upgrade to Kisan Pro (PKR 499/mo) for unlimited scans!",
            )

    # 1. Image technical validation, quality assessment & resizing
    processed_bytes, mime_type, thumb_b64, quality_report = validate_and_assess_image(
        file_bytes, filename=file.filename or "upload.jpg"
    )

    context_obj = DiagnosisContext(
        district=district.strip() if district else None,
        crop_age=crop_age.strip() if crop_age else None,
        growth_stage=growth_stage.strip() if growth_stage else None,
        affected_part=affected_part.strip() if affected_part else None,
        symptoms_duration=symptoms_duration.strip() if symptoms_duration else None,
        is_spreading=is_spreading.strip() if is_spreading else None,
        recent_weather_irrigation=recent_weather_irrigation.strip() if recent_weather_irrigation else None,
    )
    context_dict = {k: v for k, v in context_obj.model_dump().items() if v}

    # 2. Pre-AI Image Suitability Gate: request a better photo rather than guessing
    if not quality_report.is_suitable:
        logger.info(
            f"Image rejected by pre-AI quality gate: label={quality_report.quality_label}, "
            f"issues={quality_report.issues}"
        )
        plant_status = "unsupported" if quality_report.quality_label == "no_plant" else "unclear"
        return CropDiagnosisResponse(
            crop=crop or "Unknown Crop",
            image_quality=quality_report.quality_label,
            plant_status=plant_status,
            diagnosis=DiagnosisInfo(
                name="Image Unsuitable — Please Retake Photo",
                confidence=None,
                reasoning_summary=" ".join(quality_report.issues),
            ),
            symptoms=[],
            possible_causes=[],
            alternative_causes=[],
            recommended_actions=quality_report.retake_guidance
            or ["Please upload a clear, well-lit close-up photo of the affected crop leaf."],
            prevention=[
                "Capture photos in natural daylight with the affected leaf filling most of the frame."
            ],
            urgency="low",
            confidence_level="uncertain",
            decision_outcome="Uncertain",
            expert_review_needed=True,
            expert_review_status="pending_review",
            additional_info_needed=quality_report.retake_guidance,
            context_used=context_dict or None,
            language=language,
            image_data=thumb_b64,
        )

    # 3. AI Inference
    diagnosis_result = gemini_service.analyze_crop_image(
        image_bytes=processed_bytes,
        mime_type=mime_type,
        crop_type=crop,
        symptoms_note=symptoms,
        language=language,
        context=context_obj if context_dict else None,
    )
    diagnosis_result.context_used = context_dict or None

    # 3b. Retrieval-based knowledge validation (clear separation of AI vs verified facts)
    try:
        approved_refs, other_refs = retrieve_relevant_records(
            db,
            crop_name=diagnosis_result.crop or crop,
            condition_name=diagnosis_result.diagnosis.name if diagnosis_result.diagnosis else None,
        )
        if approved_refs:
            diagnosis_result.knowledge_verified = True
            diagnosis_result.knowledge_status = "expert_verified"
            diagnosis_result.verified_references = build_verified_references_payload(approved_refs)
        elif other_refs:
            diagnosis_result.knowledge_verified = False
            diagnosis_result.knowledge_status = "conflicting_or_outdated"
            diagnosis_result.verified_references = []
        else:
            diagnosis_result.knowledge_verified = False
            diagnosis_result.knowledge_status = "ai_generated_unverified"
            diagnosis_result.verified_references = []
    except Exception as kb_err:
        logger.warning(f"Knowledge retrieval notice: {kb_err}")

    # 4. Persist to database
    try:
        scan_record = ScanRecord(
            user_id=current_user.id if current_user else None,
            crop_type=diagnosis_result.crop or (crop or "Unknown"),
            plant_status=diagnosis_result.plant_status,
            diagnosis_name=diagnosis_result.diagnosis.name if diagnosis_result.diagnosis else "Unspecified",
            confidence=diagnosis_result.diagnosis.confidence if diagnosis_result.diagnosis else None,
            analysis_summary=diagnosis_result.diagnosis.reasoning_summary if diagnosis_result.diagnosis else "",
            symptoms=diagnosis_result.symptoms,
            possible_causes=diagnosis_result.possible_causes,
            alternative_causes=diagnosis_result.alternative_causes,
            recommended_actions=diagnosis_result.recommended_actions,
            prevention=diagnosis_result.prevention,
            urgency=diagnosis_result.urgency,
            confidence_level=diagnosis_result.confidence_level,
            decision_outcome=diagnosis_result.decision_outcome,
            expert_review_needed=diagnosis_result.expert_review_needed,
            expert_review_status=diagnosis_result.expert_review_status,
            additional_info_needed=diagnosis_result.additional_info_needed,
            context_metadata=context_dict or None,
            knowledge_verified=diagnosis_result.knowledge_verified,
            knowledge_status=diagnosis_result.knowledge_status,
            verified_references=diagnosis_result.verified_references,
            language=diagnosis_result.language,
            image_data=thumb_b64,
        )
        db.add(scan_record)

        # Increment quota count for user
        if current_user:
            current_user.scans_used_this_month = (current_user.scans_used_this_month or 0) + 1

        db.commit()
        db.refresh(scan_record)

        diagnosis_result.id = scan_record.id
        diagnosis_result.image_data = thumb_b64
        diagnosis_result.created_at = scan_record.created_at.isoformat()
    except Exception as e:
        logger.error(f"Failed to save scan to database: {e}", exc_info=True)
        db.rollback()

    return diagnosis_result
