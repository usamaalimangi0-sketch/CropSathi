import io
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import SessionLocal
from app.main import app
from app.models.knowledge import AgriKnowledgeRecord, PesticideProductRecord
from app.models.user import User
from app.schemas.diagnosis import CropDiagnosisResponse, DiagnosisInfo

client = TestClient(app)


def _make_leaf_bytes() -> bytes:
    img = Image.new("RGB", (300, 300), (42, 130, 48))
    draw = ImageDraw.Draw(img)
    draw.line([(150, 20), (150, 280)], fill=(180, 220, 120), width=4)
    for y in range(50, 260, 35):
        draw.line([(150, y), (60, y - 20)], fill=(160, 205, 110), width=2)
        draw.line([(150, y), (240, y - 20)], fill=(160, 205, 110), width=2)
    draw.ellipse([95, 110, 130, 145], fill=(155, 115, 45))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def _register_user(role: str = "farmer") -> tuple[str, str]:
    identifier = f"0300{uuid.uuid4().hex[:7]}"
    res = client.post(
        "/api/auth/register",
        json={
            "phone_or_email": identifier,
            "full_name": f"Test {role.title()}",
            "password": "SecurePassword123",
            "district": "Hyderabad, Sindh",
        },
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    if role != "farmer":
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.phone_or_email == identifier).first()
            user.role = role
            db.commit()
        finally:
            db.close()
    return token, identifier


def test_unverified_and_missing_chemical_dosage_blocked():
    """Never invent dosage for viral, unknown, or unverified crop/condition pairs."""
    res = client.post(
        "/api/dosage/calculate",
        json={
            "crop": "Cotton",
            "disease_or_problem": "Cotton Leaf Curl Virus (CLCuV)",
            "land_size": 4.0,
            "land_unit": "acres",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["available"] is False
    assert data["safety_status"] == "unavailable"
    assert (
        data["message"]
        == "Reliable treatment information is not available. Please consult a qualified agricultural expert."
    )
    assert data["required_quantity_liters"] == 0.0


def test_invalid_dosage_requests_rejected():
    """Invalid land_unit or non-positive land_size must be rejected cleanly."""
    bad_unit = client.post(
        "/api/dosage/calculate",
        json={
            "crop": "Wheat",
            "disease_or_problem": "Wheat Leaf Rust",
            "land_size": 2.0,
            "land_unit": "hectares",
        },
    )
    assert bad_unit.status_code == 400

    bad_size = client.post(
        "/api/dosage/calculate",
        json={
            "crop": "Wheat",
            "disease_or_problem": "Wheat Leaf Rust",
            "land_size": -1.0,
            "land_unit": "acres",
        },
    )
    assert bad_size.status_code == 422


def test_outdated_pesticide_record_rejected():
    """Outdated pesticide records (>365 days old) must not be served for dosage calculation."""
    db = SessionLocal()
    prod_id = None
    try:
        prod = PesticideProductRecord(
            crop_name="Mango",
            target_condition="Mango Hopper Outdated Test",
            active_ingredient="Imidacloprid",
            formulation="200 SL",
            product_trade_name="Test Product",
            registration_verified=True,
            rate_per_acre_ml=100.0,
            water_liters_per_acre=100.0,
            reference_source="Old Test Bulletin 2020",
            verification_date=datetime.now(timezone.utc) - timedelta(days=500),
            review_status="approved",
        )
        db.add(prod)
        db.commit()
        db.refresh(prod)
        prod_id = prod.id
    finally:
        db.close()

    try:
        res = client.post(
            "/api/dosage/calculate",
            json={
                "crop": "Mango",
                "disease_or_problem": "Mango Hopper Outdated Test",
                "land_size": 2.0,
                "land_unit": "acres",
            },
        )
        assert res.status_code == 200
        assert res.json()["available"] is False
        assert "Reliable treatment information is not available" in res.json()["message"]
    finally:
        if prod_id:
            db = SessionLocal()
            db.query(PesticideProductRecord).filter(PesticideProductRecord.id == prod_id).delete()
            db.commit()
            db.close()


def test_fertilizer_guidance_without_soil_test_avoids_precise_rates():
    """Fertilizer guidance must avoid precise rates when soil test results are unavailable."""
    res = client.post(
        "/api/dosage/fertilizer-guidance",
        json={
            "crop": "Cotton",
            "growth_stage": "Vegetative",
            "farm_area": 5.0,
            "land_unit": "acres",
            "soil_test_available": False,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["precise_rate_provided"] is False
    assert data["guidance_status"] == "soil_test_required"


@patch("app.services.gemini_service.gemini_service.analyze_crop_image")
def test_unsupported_ai_and_verified_retrieval_distinction(mock_analyze):
    """Unsupported AI conditions are labeled unverified; approved records are labeled expert_verified."""
    # 1. Unsupported / unverified condition
    mock_analyze.return_value = CropDiagnosisResponse(
        crop="Tomato",
        image_quality="good",
        plant_status="possibly_diseased",
        diagnosis=DiagnosisInfo(name="Exotic Unverified Blight", confidence=None, reasoning_summary="Spots."),
        confidence_level="moderate",
        decision_outcome="AI Guidance",
        language="en",
    )
    res1 = client.post(
        "/api/diagnose",
        files={"file": ("tomato.jpg", io.BytesIO(_make_leaf_bytes()), "image/jpeg")},
        data={"crop": "Tomato", "language": "en"},
    )
    assert res1.status_code == 200
    b1 = res1.json()
    assert b1["knowledge_verified"] is False
    assert b1["knowledge_status"] == "ai_generated_unverified"
    if b1["id"]:
        client.delete(f"/api/scans/{b1['id']}")

    # 2. Approved Wheat Leaf Rust record
    mock_analyze.return_value = CropDiagnosisResponse(
        crop="Wheat",
        image_quality="good",
        plant_status="possibly_diseased",
        diagnosis=DiagnosisInfo(name="Wheat Leaf Rust", confidence=None, reasoning_summary="Orange pustules."),
        confidence_level="moderate",
        decision_outcome="AI Guidance",
        language="en",
    )
    res2 = client.post(
        "/api/diagnose",
        files={"file": ("wheat.jpg", io.BytesIO(_make_leaf_bytes()), "image/jpeg")},
        data={"crop": "Wheat", "language": "en"},
    )
    assert res2.status_code == 200
    b2 = res2.json()
    assert b2["knowledge_verified"] is True
    assert b2["knowledge_status"] == "expert_verified"
    assert len(b2["verified_references"]) >= 1
    if b2["id"]:
        client.delete(f"/api/scans/{b2['id']}")


def test_expert_approval_workflow_authorization_and_reference_required():
    """Only authorized experts can create/approve records, and approval requires a reference_source."""
    farmer_token, _ = _register_user(role="farmer")
    expert_token, _ = _register_user(role="agronomist")

    # Farmer cannot create knowledge records
    forbidden_res = client.post(
        "/api/knowledge/records",
        json={
            "record_type": "disease",
            "crop_name": "Rice",
            "common_name": "Unauthorized Entry",
        },
        headers={"Authorization": f"Bearer {farmer_token}"},
    )
    assert forbidden_res.status_code == 403

    # Agronomist creates record
    create_res = client.post(
        "/api/knowledge/records",
        json={
            "record_type": "insect_pest",
            "crop_name": "Cotton",
            "common_name": "Pink Bollworm Test",
            "scientific_name": "Pectinophora gossypiella",
            "region_notes": {"sindh": "Late-season boll damage in Sindh."},
            "symptoms": ["Rosette flowers", "Damaged lint inside bolls"],
        },
        headers={"Authorization": f"Bearer {expert_token}"},
    )
    assert create_res.status_code == 201
    rec_id = create_res.json()["id"]
    assert create_res.json()["review_status"] == "pending_review"

    try:
        # Cannot approve without reference_source
        bad_approve = client.put(
            f"/api/knowledge/records/{rec_id}",
            json={"review_status": "approved"},
            headers={"Authorization": f"Bearer {expert_token}"},
        )
        assert bad_approve.status_code == 400

        # Approve with valid reference_source
        ok_approve = client.post(
            f"/api/knowledge/records/{rec_id}/approve",
            json={"reference_source": "Sindh Agriculture Extension IPM Bulletin"},
            headers={"Authorization": f"Bearer {expert_token}"},
        )
        assert ok_approve.status_code == 200
        approved_data = ok_approve.json()
        assert approved_data["review_status"] == "approved"
        assert approved_data["verification_date"] is not None
        assert approved_data["expert_reviewer"] == "Test Agronomist"
    finally:
        db = SessionLocal()
        db.query(AgriKnowledgeRecord).filter(AgriKnowledgeRecord.id == rec_id).delete()
        db.commit()
        db.close()
