import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, String, Text, DateTime, JSON, Float
from app.database import Base


class ScanRecord(Base):
    __tablename__ = "scans"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=True, index=True)
    crop_type = Column(String(100), nullable=False, index=True)
    plant_status = Column(String(50), nullable=False, default="unclear")
    diagnosis_name = Column(String(255), nullable=True, index=True)
    confidence = Column(Float, nullable=True)
    analysis_summary = Column(Text, nullable=True)

    # Detailed diagnosis structured blocks
    symptoms = Column(JSON, nullable=True, default=list)
    possible_causes = Column(JSON, nullable=True, default=list)
    alternative_causes = Column(JSON, nullable=True, default=list)
    recommended_actions = Column(JSON, nullable=True, default=list)
    prevention = Column(JSON, nullable=True, default=list)

    urgency = Column(String(50), nullable=False, default="moderate")
    confidence_level = Column(String(30), nullable=False, default="moderate")
    decision_outcome = Column(String(40), nullable=False, default="AI Guidance")
    expert_review_needed = Column(Boolean, nullable=False, default=False)
    expert_review_status = Column(String(30), nullable=False, default="not_required")
    additional_info_needed = Column(JSON, nullable=True, default=list)
    context_metadata = Column(JSON, nullable=True)

    # Farmer feedback & reporting
    farmer_feedback = Column(String(30), nullable=True)
    farmer_feedback_note = Column(Text, nullable=True)
    feedback_submitted_at = Column(DateTime, nullable=True)

    # Retrieval-based knowledge verification
    knowledge_verified = Column(Boolean, nullable=False, default=False)
    knowledge_status = Column(String(40), nullable=False, default="ai_generated_unverified")
    verified_references = Column(JSON, nullable=True, default=list)

    language = Column(String(10), nullable=False, default="en")

    # Store thumbnail data url or image path safely
    image_data = Column(Text, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "crop": self.crop_type,
            "plant_status": self.plant_status,
            "diagnosis": {
                "name": self.diagnosis_name or "Healthy / Unspecified",
                "confidence": self.confidence,
                "reasoning_summary": self.analysis_summary or "",
            },
            "symptoms": self.symptoms or [],
            "possible_causes": self.possible_causes or [],
            "alternative_causes": self.alternative_causes or [],
            "recommended_actions": self.recommended_actions or [],
            "prevention": self.prevention or [],
            "urgency": self.urgency or "moderate",
            "confidence_level": self.confidence_level or "moderate",
            "decision_outcome": self.decision_outcome or "AI Guidance",
            "expert_review_needed": bool(self.expert_review_needed),
            "expert_review_status": self.expert_review_status or "not_required",
            "additional_info_needed": self.additional_info_needed or [],
            "context_used": self.context_metadata,
            "farmer_feedback": self.farmer_feedback,
            "farmer_feedback_note": self.farmer_feedback_note,
            "knowledge_verified": bool(self.knowledge_verified),
            "knowledge_status": self.knowledge_status or "ai_generated_unverified",
            "verified_references": self.verified_references or [],
            "language": self.language or "en",
            "image_data": self.image_data,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
