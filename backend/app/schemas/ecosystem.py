from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class FarmerProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    district: Optional[str] = Field(None, max_length=100)
    village: Optional[str] = Field(None, max_length=120)
    farm_size_acres: Optional[float] = Field(None, ge=0.0, le=10000.0)
    preferred_language: Optional[Literal["en", "ur", "sd"]] = None
    location_consent: Optional[bool] = None
    farm_latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    farm_longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    notification_consent: Optional[bool] = None


class FarmCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    district: str = Field(..., min_length=2, max_length=100)
    village: Optional[str] = Field(None, max_length=120)
    total_area_acres: Optional[float] = Field(None, gt=0.0, le=10000.0)


class CropFieldCreate(BaseModel):
    farm_id: Optional[str] = None
    field_name: str = Field(..., min_length=1, max_length=150)
    crop_name: str = Field(..., min_length=2, max_length=100)
    cultivation_area_acres: Optional[float] = Field(None, gt=0.0, le=10000.0)
    sowing_date: Optional[str] = Field(None, max_length=30)
    growth_stage: Optional[str] = Field(None, max_length=60)
    irrigation_records: List[Dict[str, Any]] = Field(default_factory=list)
    fertilizer_records: List[Dict[str, Any]] = Field(default_factory=list)
    previous_issues: List[str] = Field(default_factory=list)


class CropFieldUpdate(BaseModel):
    growth_stage: Optional[str] = None
    new_irrigation_record: Optional[Dict[str, Any]] = None
    new_fertilizer_record: Optional[Dict[str, Any]] = None
    new_issue_note: Optional[str] = None


class ConsultationCreate(BaseModel):
    scan_id: Optional[str] = None
    crop_field_id: Optional[str] = None
    assigned_expert_id: Optional[str] = None
    crop_name: str = Field(..., min_length=2, max_length=100)
    description: str = Field(..., min_length=5, max_length=2000)
    attached_image_data: Optional[str] = None
    ai_observations: Optional[str] = None


class ConsultationReviewRequest(BaseModel):
    expert_correction: str = Field(..., min_length=3, max_length=2000)
    expert_recommendations: List[str] = Field(default_factory=list)
    status: Literal["under_review", "reviewed"] = "reviewed"
