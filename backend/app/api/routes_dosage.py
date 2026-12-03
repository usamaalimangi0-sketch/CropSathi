import math
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.lead import DealerLeadRecord
from app.models.knowledge import PesticideProductRecord
from app.core.security import get_current_user_optional
from app.services.dealer_service import dealer_service, PAKISTAN_AGRI_DEALERS
from app.services.knowledge_service import ensure_initial_knowledge_seeded, is_record_outdated
from app.schemas.monetization import (
    DosageCalculatorRequest,
    DosageCalculatorResponse,
    LeadConnectRequest,
    LeadConnectResponse,
)
from app.schemas.knowledge import FertilizerGuidanceRequest, FertilizerGuidanceResponse

router = APIRouter(prefix="/dosage", tags=["Dosage & Dealer Lead Generation"])

UNAVAILABLE_TREATMENT_MSG = (
    "Reliable treatment information is not available. Please consult a qualified agricultural expert."
)


@router.post("/calculate", response_model=DosageCalculatorResponse)
def calculate_crop_dosage(
    payload: DosageCalculatorRequest,
    db: Session = Depends(get_db),
):
    """
    Calculate verified chemical dosage, water volume, 20L sprayer tanks, and safety
    metadata ONLY when an approved, registered, non-outdated crop-and-condition
    specific record exists. Never invents pesticide dosages.
    """
    unit_norm = payload.land_unit.lower().strip()
    if unit_norm not in ("acres", "kanals"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid land_unit. Supported units are 'acres' and 'kanals'.",
        )

    acres = payload.land_size if unit_norm == "acres" else payload.land_size / 8.0

    ensure_initial_knowledge_seeded(db)

    crop_norm = payload.crop.lower().strip()
    problem_norm = payload.disease_or_problem.lower().strip()

    candidates = (
        db.query(PesticideProductRecord)
        .filter(PesticideProductRecord.crop_name.ilike(crop_norm))
        .all()
    )

    matched_product: Optional[PesticideProductRecord] = None
    for prod in candidates:
        target = (prod.target_condition or "").lower().strip()
        if not target:
            continue
        if target == problem_norm or target in problem_norm or problem_norm in target:
            # Strict safety & verification gates
            if (
                prod.review_status == "approved"
                and prod.registration_verified is True
                and bool(prod.reference_source and prod.reference_source.strip())
                and not is_record_outdated(prod.verification_date)
                and (prod.rate_per_acre_ml or 0) > 0
                and (prod.water_liters_per_acre or 0) > 0
            ):
                matched_product = prod
                break

    if not matched_product:
        return DosageCalculatorResponse(
            available=False,
            safety_status="unavailable",
            message=UNAVAILABLE_TREATMENT_MSG,
            crop=payload.crop,
            problem=payload.disease_or_problem,
            land_size_acres=round(acres, 2),
            instructions=[UNAVAILABLE_TREATMENT_MSG],
        )

    total_water = acres * matched_product.water_liters_per_acre
    total_chemical_ml = acres * matched_product.rate_per_acre_ml
    tanks_count = math.ceil(total_water / 20.0)
    total_cost = round(acres * (matched_product.estimated_cost_per_acre_pkr or 0.0), 2)

    return DosageCalculatorResponse(
        available=True,
        safety_status="verified",
        message="Verified crop-specific label parameters retrieved. Always confirm the physical bottle label before mixing.",
        crop=payload.crop,
        problem=payload.disease_or_problem,
        land_size_acres=round(acres, 2),
        chemical_active=matched_product.active_ingredient,
        formulation=matched_product.formulation,
        product_trade_name=matched_product.product_trade_name,
        recommended_partner=matched_product.recommended_partner or "Authorized Local Agri-Dealer",
        registration_number=matched_product.registration_number,
        registration_verified=True,
        required_quantity_liters=round(total_chemical_ml / 1000.0, 2),
        water_volume_liters=round(total_water, 1),
        sprayer_tanks_20l=tanks_count,
        estimated_spray_cost_pkr=total_cost,
        application_method=matched_product.application_method,
        ppe_requirements=matched_product.ppe_requirements or [],
        pre_harvest_interval_days=matched_product.pre_harvest_interval_days,
        re_entry_interval_hours=matched_product.re_entry_interval_hours,
        reference_source=matched_product.reference_source,
        verification_date=matched_product.verification_date.isoformat() if matched_product.verification_date else None,
        instructions=matched_product.approved_label_instructions or [],
    )


@router.post("/fertilizer-guidance", response_model=FertilizerGuidanceResponse)
def get_fertilizer_guidance(payload: FertilizerGuidanceRequest):
    """
    Separate fertilizer advisory endpoint. Avoids giving precise chemical application
    rates when reliable soil test results and crop context are unavailable.
    """
    stage = (payload.growth_stage or "Not specified").strip()
    has_soil_data = bool(payload.soil_test_available and payload.soil_npk_notes and payload.soil_npk_notes.strip())

    if not has_soil_data:
        return FertilizerGuidanceResponse(
            crop=payload.crop,
            growth_stage=stage,
            soil_test_available=False,
            precise_rate_provided=False,
            guidance_status="soil_test_required",
            summary=(
                f"Precise fertilizer application rates for {payload.crop} are not provided without soil test "
                "results to avoid nutrient imbalance, salinity buildup, and wasted cost."
            ),
            recommendations=[
                "Collect a composite soil sample (0–15 cm depth) and submit it to your nearest provincial Soil Fertility Lab.",
                "Record previous fertilizer applications (Urea, DAP, SOP/MOP, Zinc) before scheduling top-dressing.",
                "Apply organic farmyard manure or compost during land preparation where available.",
                "Consult your local agricultural extension officer for district-specific NPK schedules.",
            ],
            safety_notice="Fertilizer guidance is separate from pesticide/disease treatment. Never mix fertilizers with unverified sprays.",
        )

    return FertilizerGuidanceResponse(
        crop=payload.crop,
        growth_stage=stage,
        soil_test_available=True,
        precise_rate_provided=False,
        guidance_status="context_recorded_expert_calibration",
        summary=(
            f"Soil test context recorded for {payload.crop} ({stage}). Review your lab report with a local "
            "agronomist to finalize exact bag/acre splits."
        ),
        recommendations=[
            f"Soil test notes: {payload.soil_npk_notes}",
            f"Previous application noted: {payload.previous_fertilizer_application or 'None reported'}",
            "Split nitrogen applications across active vegetative and reproductive stages to reduce leaching.",
            "Avoid top-dressing nitrogen during waterlogged conditions or severe heatwaves.",
        ],
        safety_notice="Confirm final nutrient quantities with a qualified agronomist based on your lab NPK values.",
    )


@router.get("/dealers")
def get_nearby_dealers(district: Optional[str] = Query(None)):
    """Retrieve verified pesticide and fertilizer dealers near farmer's district."""
    return dealer_service.get_dealers_for_district(district)


@router.post("/leads", response_model=LeadConnectResponse)
def record_dealer_lead(
    payload: LeadConnectRequest,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    """
    Record B2B lead generation event when farmer connects with a dealer
    to purchase recommended pesticides or fertilizers.
    """
    dealer = next((d for d in PAKISTAN_AGRI_DEALERS if d["id"] == payload.dealer_id), None)
    if not dealer:
        raise HTTPException(status_code=404, detail="Dealer not found.")

    lead = DealerLeadRecord(
        user_id=current_user.id if current_user else None,
        dealer_id=dealer["id"],
        dealer_name=dealer["name"],
        district=dealer["district"],
        crop=payload.crop,
        chemical_prescribed=payload.chemical_prescribed or "General Recommendation",
        estimated_commission_pkr=100.0,
        status="generated",
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)

    wa_msg = f"Assalam-o-Alaikum, I was referred by CropSathi AI. I need {payload.chemical_prescribed or 'certified spray'} for my {payload.crop} crop in {dealer['district']}."
    encoded_msg = wa_msg.replace(" ", "%20")
    whatsapp_url = f"https://wa.me/{dealer['whatsapp']}?text={encoded_msg}"

    return LeadConnectResponse(
        success=True,
        lead_id=lead.id,
        dealer_name=dealer["name"],
        whatsapp_url=whatsapp_url,
        phone=dealer["phone"],
        message=f"Connecting with {dealer['name']}. You can message them directly on WhatsApp or call.",
    )
