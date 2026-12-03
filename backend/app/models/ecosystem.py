import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, JSON, String, Text
from app.database import Base


class Farm(Base):
    __tablename__ = "farms"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(150), nullable=False)
    district = Column(String(100), nullable=False)
    village = Column(String(120), nullable=True)
    total_area_acres = Column(Float, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "district": self.district,
            "village": self.village,
            "total_area_acres": self.total_area_acres,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CropFieldRecord(Base):
    __tablename__ = "crop_field_records"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    farm_id = Column(String(36), ForeignKey("farms.id"), nullable=True, index=True)
    field_name = Column(String(150), nullable=False)
    crop_name = Column(String(100), nullable=False, index=True)
    cultivation_area_acres = Column(Float, nullable=True)
    sowing_date = Column(String(30), nullable=True)
    growth_stage = Column(String(60), nullable=True)

    irrigation_records = Column(JSON, nullable=True, default=list)
    fertilizer_records = Column(JSON, nullable=True, default=list)
    previous_issues = Column(JSON, nullable=True, default=list)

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
            "user_id": self.user_id,
            "farm_id": self.farm_id,
            "field_name": self.field_name,
            "crop_name": self.crop_name,
            "cultivation_area_acres": self.cultivation_area_acres,
            "sowing_date": self.sowing_date,
            "growth_stage": self.growth_stage,
            "irrigation_records": self.irrigation_records or [],
            "fertilizer_records": self.fertilizer_records or [],
            "previous_issues": self.previous_issues or [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ExpertConsultation(Base):
    __tablename__ = "expert_consultations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    farmer_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    scan_id = Column(String(36), ForeignKey("scans.id"), nullable=True, index=True)
    crop_field_id = Column(String(36), ForeignKey("crop_field_records.id"), nullable=True, index=True)
    assigned_expert_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)

    crop_name = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    attached_image_data = Column(Text, nullable=True)
    ai_observations = Column(Text, nullable=True)

    status = Column(String(30), default="submitted", nullable=False, index=True)  # submitted, under_review, reviewed
    expert_correction = Column(Text, nullable=True)
    expert_recommendations = Column(JSON, nullable=True, default=list)
    reviewed_by_name = Column(String(150), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "farmer_id": self.farmer_id,
            "scan_id": self.scan_id,
            "crop_field_id": self.crop_field_id,
            "assigned_expert_id": self.assigned_expert_id,
            "crop_name": self.crop_name,
            "description": self.description,
            "attached_image_data": self.attached_image_data,
            "ai_observations": self.ai_observations,
            "status": self.status,
            "expert_correction": self.expert_correction,
            "expert_recommendations": self.expert_recommendations or [],
            "reviewed_by_name": self.reviewed_by_name,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class FarmerNotification(Base):
    __tablename__ = "farmer_notifications"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    notification_type = Column(String(40), nullable=False)  # expert_response, weather_alert, follow_up_reminder, crop_update
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    related_entity_id = Column(String(36), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "notification_type": self.notification_type,
            "title": self.title,
            "message": self.message,
            "is_read": bool(self.is_read),
            "related_entity_id": self.related_entity_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
