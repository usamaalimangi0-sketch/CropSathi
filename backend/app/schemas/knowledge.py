from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class KnowledgeRecordCreate(BaseModel):
    record_type: Literal[
        "crop",
        "disease",
        "insect_pest",
        "nutrient_deficiency",
        "environmental_stress",
        "treatment",
        "preventive_practice",
    ]
    crop_name: str = Field(..., min_length=2, max_length=100)
    common_name: str = Field(..., min_length=2, max_length=200)
    scientific_name: Optional[str] = Field(None, max_length=200)
    local_names: Dict[str, str] = Field(default_factory=dict)
    region_notes: Dict[str, str] = Field(default_factory=dict)
    symptoms: List[str] = Field(default_factory=list)
    similar_conditions: List[str] = Field(default_factory=list)
    affected_growth_stages: List[str] = Field(default_factory=list)
    severity_indicators: List[str] = Field(default_factory=list)
    verified_recommendations: List[str] = Field(default_factory=list)
    preventive_practices: List[str] = Field(default_factory=list)
    reference_source: Optional[str] = None


class KnowledgeRecordUpdate(BaseModel):
    common_name: Optional[str] = None
    scientific_name: Optional[str] = None
    local_names: Optional[Dict[str, str]] = None
    region_notes: Optional[Dict[str, str]] = None
    symptoms: Optional[List[str]] = None
    similar_conditions: Optional[List[str]] = None
    affected_growth_stages: Optional[List[str]] = None
    severity_indicators: Optional[List[str]] = None
    verified_recommendations: Optional[List[str]] = None
    preventive_practices: Optional[List[str]] = None
    reference_source: Optional[str] = None
    review_status: Optional[Literal["draft", "pending_review", "approved", "outdated", "rejected"]] = None


class KnowledgeApprovalRequest(BaseModel):
    reference_source: str = Field(..., min_length=5, description="Verified agricultural reference source or institution")
    expert_reviewer: Optional[str] = Field(None, description="Defaults to authenticated expert's full name")
    notes: Optional[str] = None


class PesticideApprovalRequest(BaseModel):
    reference_source: str = Field(..., min_length=5)
    registration_number: Optional[str] = None
    registration_verified: bool = True
    expert_reviewer: Optional[str] = None


class FertilizerGuidanceRequest(BaseModel):
    crop: str = Field(..., min_length=2)
    growth_stage: Optional[str] = None
    farm_area: Optional[float] = Field(None, gt=0, le=5000)
    land_unit: str = Field("acres", description="acres or kanals")
    soil_test_available: bool = False
    soil_npk_notes: Optional[str] = None
    previous_fertilizer_application: Optional[str] = None


class FertilizerGuidanceResponse(BaseModel):
    crop: str
    growth_stage: str
    soil_test_available: bool
    precise_rate_provided: bool
    guidance_status: str
    summary: str
    recommendations: List[str]
    safety_notice: str
