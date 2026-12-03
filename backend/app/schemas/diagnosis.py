from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class DiagnosisContext(BaseModel):
    """Optional field context provided by the farmer to improve diagnostic reasoning."""
    district: Optional[str] = Field(None, description="Farming district, e.g. Sukkur, Multan")
    crop_age: Optional[str] = Field(None, description="Approximate crop age, e.g. 45 days")
    growth_stage: Optional[str] = Field(None, description="e.g. Seedling, Vegetative, Flowering, Fruiting, Maturity")
    affected_part: Optional[str] = Field(None, description="e.g. Upper leaves, Lower leaves, Stem, Fruit, Whole plant")
    symptoms_duration: Optional[str] = Field(None, description="How long symptoms have been visible, e.g. 3-5 days")
    is_spreading: Optional[str] = Field(None, description="Whether condition is spreading: yes, no, unknown")
    recent_weather_irrigation: Optional[str] = Field(None, description="Recent rain, heatwave, or irrigation notes")


class DiagnosisInfo(BaseModel):
    name: str = Field(default="Unspecified", description="Suspected condition name, 'Healthy', or 'Uncertain / Retake Needed'")
    confidence: Optional[float] = Field(
        None,
        description="Confidence score between 0.0 and 1.0 if calibrated; null when uncalibrated or uncertain",
    )
    reasoning_summary: str = Field(default="", description="Visible evidence and agronomic reasoning")


class CropDiagnosisResponse(BaseModel):
    id: Optional[str] = Field(None, description="Unique scan ID if persisted")
    crop: str = Field(default="Crop", description="Crop type analyzed, e.g. Cotton, Wheat, Rice")
    image_quality: str = Field(
        default="good",
        description="Assessment of image quality: good, blurry, low, too_distant, insufficient_detail, no_plant, unclear",
    )
    plant_status: str = Field(
        default="possibly_diseased",
        description="healthy, possibly_diseased, abiotic_stress, nutrient_deficiency, pest_damage, unclear, or unsupported",
    )
    diagnosis: DiagnosisInfo = Field(default_factory=DiagnosisInfo)
    symptoms: List[str] = Field(default_factory=list, description="Visible leaf or plant symptoms")
    possible_causes: List[str] = Field(default_factory=list, description="Biological, environmental, nutrient, or pest causes")
    alternative_causes: List[str] = Field(default_factory=list, description="Differential/alternative possible causes to rule out")
    recommended_actions: List[str] = Field(default_factory=list, description="Practical, prioritized next steps")
    prevention: List[str] = Field(default_factory=list, description="Long-term cultural and preventive practices")
    urgency: str = Field(default="moderate", description="low, moderate, high, or critical")
    confidence_level: str = Field(
        default="moderate",
        description="Qualitative confidence level: high, moderate, low, or uncertain (uncalibrated)",
    )
    decision_outcome: Literal["AI Guidance", "Expert Reviewed", "Uncertain"] = Field(
        default="AI Guidance",
        description="Decision routing outcome: AI Guidance, Expert Reviewed, or Uncertain",
    )
    expert_review_needed: bool = Field(
        default=False,
        description="Whether verification by a human agronomist/extension officer is recommended",
    )
    expert_review_status: str = Field(
        default="not_required",
        description="not_required, pending_review, or reviewed",
    )
    additional_info_needed: List[str] = Field(
        default_factory=list,
        description="Specific photos or field details needed when diagnosis is uncertain",
    )
    context_used: Optional[Dict[str, Any]] = Field(
        None,
        description="Optional field context submitted with the scan",
    )
    farmer_feedback: Optional[str] = Field(None, description="accurate, incorrect, or partially_accurate")
    farmer_feedback_note: Optional[str] = Field(None, description="Optional farmer correction or note")
    knowledge_verified: bool = Field(
        default=False,
        description="True only when matched against an expert-approved, non-outdated agricultural knowledge record",
    )
    knowledge_status: str = Field(
        default="ai_generated_unverified",
        description="expert_verified, ai_generated_unverified, or conflicting_or_outdated",
    )
    verified_references: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Expert-verified agricultural knowledge records retrieved for this condition",
    )
    language: str = Field(default="en", description="Response language: en, ur, or sd")
    disclaimer: str = Field(
        default="AI-generated guidance for educational and decision support (uncalibrated model). Please verify critical or uncertain crop conditions with a certified local agronomist or agricultural extension officer.",
        description="Agricultural guidance disclaimer",
    )
    image_data: Optional[str] = Field(None, description="Base64 thumbnail representation of analyzed image")
    created_at: Optional[str] = Field(None, description="ISO timestamp")
    is_mock: bool = Field(default=False, description="Whether this is a synthetic mock result")


class ScanFeedbackRequest(BaseModel):
    feedback: Literal["accurate", "incorrect", "partially_accurate"] = Field(
        ..., description="Farmer assessment of diagnosis accuracy"
    )
    note: Optional[str] = Field(
        None, max_length=1000, description="Optional farmer note or actual observed condition"
    )
    expert_review_status: Optional[Literal["not_required", "pending_review", "reviewed"]] = Field(
        None, description="Optional update to expert review status"
    )


class ScanFeedbackResponse(BaseModel):
    success: bool
    scan_id: str
    farmer_feedback: str
    farmer_feedback_note: Optional[str] = None
    expert_review_status: str
    decision_outcome: str
    message: str


class ScanListItem(BaseModel):
    id: str
    crop: str
    plant_status: str
    diagnosis_name: Optional[str]
    confidence: Optional[float]
    confidence_level: Optional[str] = None
    decision_outcome: Optional[str] = None
    expert_review_needed: Optional[bool] = None
    expert_review_status: Optional[str] = None
    farmer_feedback: Optional[str] = None
    analysis_summary: Optional[str]
    urgency: str
    created_at: Optional[str]
    image_data: Optional[str]


class ScanListResponse(BaseModel):
    total: int
    items: List[ScanListItem]
