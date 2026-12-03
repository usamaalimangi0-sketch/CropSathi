import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, JSON, String, Text
from app.database import Base


class AgriKnowledgeRecord(Base):
    """
    Structured agricultural knowledge record covering crops, diseases, insect pests,
    nutrient deficiencies, environmental stresses, treatments, and preventive practices.
    """

    __tablename__ = "agri_knowledge_records"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    record_type = Column(
        String(40), nullable=False, index=True
    )  # crop, disease, insect_pest, nutrient_deficiency, environmental_stress, treatment, preventive_practice
    crop_name = Column(String(100), nullable=False, index=True)
    common_name = Column(String(200), nullable=False, index=True)
    scientific_name = Column(String(200), nullable=True)
    local_names = Column(JSON, nullable=True, default=dict)  # {"ur": "...", "sd": "...", "sindh_local": "..."}
    region_notes = Column(JSON, nullable=True, default=dict)  # {"sindh": "...", "punjab": "..."}

    symptoms = Column(JSON, nullable=True, default=list)
    similar_conditions = Column(JSON, nullable=True, default=list)
    affected_growth_stages = Column(JSON, nullable=True, default=list)
    severity_indicators = Column(JSON, nullable=True, default=list)

    verified_recommendations = Column(JSON, nullable=True, default=list)
    preventive_practices = Column(JSON, nullable=True, default=list)

    # Governance & verification metadata
    reference_source = Column(Text, nullable=True)
    verification_date = Column(DateTime, nullable=True)
    expert_reviewer = Column(String(150), nullable=True)
    review_status = Column(
        String(30), nullable=False, default="pending_review", index=True
    )  # draft, pending_review, approved, outdated, rejected

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def to_dict(self):
        return {
            "id": self.id,
            "record_type": self.record_type,
            "crop_name": self.crop_name,
            "common_name": self.common_name,
            "scientific_name": self.scientific_name,
            "local_names": self.local_names or {},
            "region_notes": self.region_notes or {},
            "symptoms": self.symptoms or [],
            "similar_conditions": self.similar_conditions or [],
            "affected_growth_stages": self.affected_growth_stages or [],
            "severity_indicators": self.severity_indicators or [],
            "verified_recommendations": self.verified_recommendations or [],
            "preventive_practices": self.preventive_practices or [],
            "reference_source": self.reference_source,
            "verification_date": self.verification_date.isoformat() if self.verification_date else None,
            "expert_reviewer": self.expert_reviewer,
            "review_status": self.review_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class PesticideProductRecord(Base):
    """
    Verified crop-and-condition-specific pesticide registration and safety record.
    Dosage calculations are ONLY permitted when registration_verified=True,
    review_status='approved', reference_source is present, and record is not outdated.
    """

    __tablename__ = "pesticide_products"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    knowledge_record_id = Column(String(36), nullable=True, index=True)
    crop_name = Column(String(100), nullable=False, index=True)
    target_condition = Column(String(200), nullable=False, index=True)

    active_ingredient = Column(String(200), nullable=False)
    formulation = Column(String(100), nullable=False)
    product_trade_name = Column(String(200), nullable=False)
    recommended_partner = Column(String(150), nullable=True)
    registration_number = Column(String(100), nullable=True)
    registration_verified = Column(Boolean, default=False, nullable=False)

    rate_per_acre_ml = Column(Float, nullable=True)
    water_liters_per_acre = Column(Float, nullable=True)
    estimated_cost_per_acre_pkr = Column(Float, nullable=True)

    approved_label_instructions = Column(JSON, nullable=True, default=list)
    application_method = Column(Text, nullable=True)
    ppe_requirements = Column(JSON, nullable=True, default=list)
    pre_harvest_interval_days = Column(Integer, nullable=True)
    re_entry_interval_hours = Column(Integer, nullable=True)

    reference_source = Column(Text, nullable=True)
    verification_date = Column(DateTime, nullable=True)
    expert_reviewer = Column(String(150), nullable=True)
    review_status = Column(
        String(30), nullable=False, default="pending_review", index=True
    )  # draft, pending_review, approved, outdated, rejected

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "knowledge_record_id": self.knowledge_record_id,
            "crop_name": self.crop_name,
            "target_condition": self.target_condition,
            "active_ingredient": self.active_ingredient,
            "formulation": self.formulation,
            "product_trade_name": self.product_trade_name,
            "recommended_partner": self.recommended_partner,
            "registration_number": self.registration_number,
            "registration_verified": bool(self.registration_verified),
            "rate_per_acre_ml": self.rate_per_acre_ml,
            "water_liters_per_acre": self.water_liters_per_acre,
            "estimated_cost_per_acre_pkr": self.estimated_cost_per_acre_pkr,
            "approved_label_instructions": self.approved_label_instructions or [],
            "application_method": self.application_method,
            "ppe_requirements": self.ppe_requirements or [],
            "pre_harvest_interval_days": self.pre_harvest_interval_days,
            "re_entry_interval_hours": self.re_entry_interval_hours,
            "reference_source": self.reference_source,
            "verification_date": self.verification_date.isoformat() if self.verification_date else None,
            "expert_reviewer": self.expert_reviewer,
            "review_status": self.review_status,
        }
