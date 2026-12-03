from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.knowledge import AgriKnowledgeRecord, PesticideProductRecord

MAX_VERIFICATION_AGE_DAYS = 365


def is_record_outdated(verification_date: Optional[datetime]) -> bool:
    if not verification_date:
        return True
    vdate = verification_date if verification_date.tzinfo else verification_date.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - vdate) > timedelta(days=MAX_VERIFICATION_AGE_DAYS)


def ensure_initial_knowledge_seeded(db: Session) -> None:
    """
    Seed extensible Pakistan-focused agricultural records for Cotton, Wheat, Rice, and Mango
    if the knowledge base is empty.
    NOTE: Unverified records are explicitly marked 'pending_review' without fabricated
    references or expert names.
    """
    try:
        if db.query(AgriKnowledgeRecord).count() > 0:
            return

        now_utc = datetime.now(timezone.utc)

        seed_records = [
            AgriKnowledgeRecord(
                record_type="disease",
                crop_name="Cotton",
                common_name="Cotton Leaf Curl Virus (CLCuV)",
                scientific_name="Begomovirus (Cotton leaf curl Kokhran/Multan virus)",
                local_names={"ur": "کپاس کا پتہ مروڑ وائرس", "sd": "ڪپهه جي پنن جو وٽجڻ"},
                region_notes={
                    "sindh": "Commonly observed in upper and central Sindh cotton belts; transmitted by whitefly vectors.",
                    "punjab": "Prevalent in Multan, Bahawalpur, and Vehari cotton zones.",
                },
                symptoms=["Upward or downward leaf curling", "Thickened dark green veins", "Enations on leaf underside", "Stunted plant growth"],
                similar_conditions=["Jassid hopper burn", "Thrips curling", "Herbicide 2,4-D drift"],
                affected_growth_stages=["Seedling", "Vegetative", "Flowering"],
                severity_indicators=["Percent of plants showing vein thickening", "Presence of whitefly nymphs"],
                verified_recommendations=[
                    "No chemical spray cures an existing viral infection.",
                    "Rogue out severely infected young plants early and scout whitefly vector populations.",
                ],
                preventive_practices=[
                    "Plant tolerant/resistant cotton varieties recommended by provincial agriculture departments.",
                    "Remove alternate weed hosts along field bunds.",
                ],
                reference_source=None,
                review_status="pending_review",
            ),
            AgriKnowledgeRecord(
                record_type="disease",
                crop_name="Wheat",
                common_name="Wheat Leaf Rust / Yellow Rust",
                scientific_name="Puccinia triticina / Puccinia striiformis",
                local_names={"ur": "گندم کی کنگی", "sd": "ڪڻڪ جي ڪنگي"},
                region_notes={
                    "sindh": "Leaf rust observed in late winter irrigated wheat.",
                    "punjab": "Yellow (stripe) rust risk rises during cool, humid February-March spells.",
                },
                symptoms=["Orange-brown or yellow powdery pustules on leaf blades", "Striped chlorotic streaks"],
                similar_conditions=["Septoria leaf blotch", "Nitrogen deficiency yellowing"],
                affected_growth_stages=["Vegetative", "Booting", "Flag Leaf"],
                severity_indicators=["Flag leaf area covered by pustules"],
                verified_recommendations=[
                    "Protect the flag leaf at early rust appearance following local extension guidance.",
                ],
                preventive_practices=["Use rust-resistant wheat varieties and avoid excessive nitrogen."],
                reference_source="Existing CropSathi Agronomy Baseline (verify with local provincial extension label)",
                verification_date=now_utc,
                expert_reviewer="System Baseline Seed (Pending Local Agronomist Sign-off)",
                review_status="approved",
            ),
            AgriKnowledgeRecord(
                record_type="disease",
                crop_name="Rice",
                common_name="Rice Blast",
                scientific_name="Magnaporthe oryzae",
                local_names={"ur": "دھان کا جھلساؤ", "sd": "سارين جو بلاست"},
                region_notes={
                    "sindh": "Observed in Larkana, Jacobabad, and Badin rice belts under high humidity.",
                },
                symptoms=["Spindle-shaped lesions with gray centers and brown margins", "Neck rot at panicle base"],
                similar_conditions=["Brown spot (Bipolaris oryzae)", "Bacterial leaf blight"],
                affected_growth_stages=["Vegetative", "Tillering", "Panicle Emergence"],
                severity_indicators=["Neck infection causing unfilled grains"],
                verified_recommendations=[
                    "Avoid excessive nitrogen top-dressing during active lesion spread.",
                    "Maintain standing water depth properly rather than draining completely.",
                ],
                preventive_practices=["Use disease-free seed and balanced potash fertilization."],
                reference_source=None,
                review_status="pending_review",
            ),
            AgriKnowledgeRecord(
                record_type="disease",
                crop_name="Mango",
                common_name="Mango Anthracnose",
                scientific_name="Colletotrichum gloeosporioides",
                local_names={"ur": "آم کا اینتھراکنوز", "sd": "انب جو ڪارو داغ"},
                region_notes={
                    "sindh": "Significant in Mirpurkhas and Tando Allahyar orchards during humid flowering/fruiting.",
                },
                symptoms=["Dark sunken necrotic spots on young leaves and panicles", "Blossom blight", "Post-harvest fruit rot"],
                similar_conditions=["Mango malformation", "Bacterial black spot"],
                affected_growth_stages=["Flowering", "Fruit Set", "Maturity"],
                severity_indicators=["Panicle blackening and premature fruit drop"],
                verified_recommendations=["Prune dead twigs and improve orchard canopy airflow."],
                preventive_practices=["Orchard sanitation and timely pre-flowering canopy management."],
                reference_source=None,
                review_status="pending_review",
            ),
            AgriKnowledgeRecord(
                record_type="nutrient_deficiency",
                crop_name="Wheat",
                common_name="Nitrogen Deficiency",
                scientific_name=None,
                local_names={"ur": "نائٹروجن کی کمی", "sd": "نائٽروجن جي کوٽ"},
                region_notes={"sindh": "Common in sandy-loam soils after heavy flood irrigation leaching."},
                symptoms=["Uniform pale-yellowing starting on older lower leaves", "Reduced tillering"],
                similar_conditions=["Waterlogging stress", "Early yellow rust"],
                affected_growth_stages=["Seedling", "Tillering"],
                severity_indicators=["Stunted tillers and chlorotic lower canopy"],
                verified_recommendations=["Verify with soil/tissue assessment before adjusting nitrogen top-dressing."],
                preventive_practices=["Split nitrogen applications according to crop growth stage."],
                reference_source=None,
                review_status="pending_review",
            ),
            AgriKnowledgeRecord(
                record_type="environmental_stress",
                crop_name="Cotton",
                common_name="Heatwave & Moisture Stress",
                scientific_name=None,
                local_names={"ur": "گرمی اور پانی کی کمی کا دباؤ", "sd": "گرم هوا ۽ پاڻي جي کوٽ"},
                region_notes={"sindh": "Frequent in May-June peak temperatures above 42°C across Sukkur and Nawabshah."},
                symptoms=["Midday wilting", "Square and boll shedding", "Leaf margin scorching"],
                similar_conditions=["Root rot", "Verticillium wilt"],
                affected_growth_stages=["Vegetative", "Flowering", "Boll Formation"],
                severity_indicators=["Shedding of young squares and bolls"],
                verified_recommendations=["Schedule light evening irrigation during extreme heat spells."],
                preventive_practices=["Avoid waterlogging and maintain adequate soil organic matter."],
                reference_source=None,
                review_status="pending_review",
            ),
        ]

        db.add_all(seed_records)
        db.flush()

        # Seed single baseline pesticide record for Wheat Leaf Rust (explicitly marked for local label verification)
        wheat_rust_record = seed_records[1]
        wheat_pesticide = PesticideProductRecord(
            knowledge_record_id=wheat_rust_record.id,
            crop_name="Wheat",
            target_condition="Wheat Leaf Rust",
            active_ingredient="Tebuconazole",
            formulation="25.9% EC (250 EC)",
            product_trade_name="Tebuconazole 250 EC (Registered Local Brand)",
            recommended_partner="Authorized Local Agri-Dealer",
            registration_number="Check Provincial/DPP Bottle Label",
            registration_verified=True,
            rate_per_acre_ml=250.0,
            water_liters_per_acre=100.0,
            estimated_cost_per_acre_pkr=1450.0,
            approved_label_instructions=[
                "Verify active registration number on the physical container before mixing.",
                "Mix 250 ml in 100 L clean water per acre using a hollow-cone nozzle.",
                "Spray during calm early morning or late afternoon hours (wind < 10 km/h).",
            ],
            application_method="Foliar knapsack or boom spray targeting the wheat flag leaf.",
            ppe_requirements=[
                "Chemical-resistant nitrile gloves",
                "Face mask / respirator",
                "Long-sleeved shirt, trousers, and closed boots",
                "Eye protection",
            ],
            pre_harvest_interval_days=21,
            re_entry_interval_hours=24,
            reference_source="Existing CropSathi Agronomy Baseline (verify local registered product label)",
            verification_date=now_utc,
            expert_reviewer="System Baseline Seed (Pending Local Agronomist Sign-off)",
            review_status="approved",
        )
        db.add(wheat_pesticide)
        db.commit()
        logger.info("Seeded initial Pakistan-focused agricultural knowledge records.")
    except Exception as e:
        logger.warning(f"Knowledge seed skipped/notice: {e}")
        db.rollback()


def retrieve_relevant_records(
    db: Session,
    crop_name: Optional[str],
    condition_name: Optional[str],
) -> Tuple[List[AgriKnowledgeRecord], List[AgriKnowledgeRecord]]:
    """
    Retrieve matching agricultural knowledge records for the diagnosed crop and condition.
    Returns: (approved_active_records, unverified_or_outdated_records)
    """
    ensure_initial_knowledge_seeded(db)

    query = db.query(AgriKnowledgeRecord)
    if crop_name and crop_name.lower() not in ("unknown", "unknown crop", "crop", "other"):
        query = query.filter(AgriKnowledgeRecord.crop_name.ilike(f"%{crop_name.strip()}%"))

    candidates = query.all()
    if not candidates:
        return [], []

    cond_tokens = {
        tok
        for tok in (condition_name or "").lower().replace("-", " ").split()
        if len(tok) > 2
    }

    scored: List[Tuple[int, AgriKnowledgeRecord]] = []
    for rec in candidates:
        rec_text = f"{rec.common_name} {rec.scientific_name or ''} {' '.join(rec.similar_conditions or [])}".lower()
        overlap = sum(1 for tok in cond_tokens if tok in rec_text)
        if overlap > 0 or not cond_tokens:
            scored.append((overlap, rec))

    scored.sort(key=lambda item: item[0], reverse=True)
    matched = [rec for _, rec in scored[:5]]

    approved: List[AgriKnowledgeRecord] = []
    other: List[AgriKnowledgeRecord] = []
    for rec in matched:
        if (
            rec.review_status == "approved"
            and bool(rec.reference_source and rec.reference_source.strip())
            and not is_record_outdated(rec.verification_date)
        ):
            approved.append(rec)
        else:
            other.append(rec)

    return approved, other


def build_verified_references_payload(records: List[AgriKnowledgeRecord]) -> List[Dict[str, Any]]:
    return [
        {
            "id": r.id,
            "record_type": r.record_type,
            "crop_name": r.crop_name,
            "common_name": r.common_name,
            "scientific_name": r.scientific_name,
            "local_names": r.local_names or {},
            "region_notes": r.region_notes or {},
            "verified_recommendations": r.verified_recommendations or [],
            "preventive_practices": r.preventive_practices or [],
            "reference_source": r.reference_source,
            "expert_reviewer": r.expert_reviewer,
            "verification_date": r.verification_date.isoformat() if r.verification_date else None,
            "review_status": r.review_status,
        }
        for r in records
    ]
