import os
import sys
import uuid
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import SessionLocal
from app.main import app
from app.models.user import User

client = TestClient(app)


def _create_user(role: str = "farmer", verified_expert: bool = False) -> tuple[str, str]:
    identifier = f"0345{uuid.uuid4().hex[:7]}"
    res = client.post(
        "/api/auth/register",
        json={
            "phone_or_email": identifier,
            "full_name": f"User {identifier[-4:]}",
            "password": "Password123!",
            "district": "Sukkur, Sindh",
        },
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    user_id = res.json()["user"]["id"]
    if role != "farmer" or verified_expert:
        db = SessionLocal()
        try:
            u = db.query(User).filter(User.id == user_id).first()
            u.role = role
            u.is_verified_expert = verified_expert
            db.commit()
        finally:
            db.close()
    return token, user_id


def test_farmer_profile_and_location_consent():
    """Location coordinates are stored only when location_consent is True and cleared when False."""
    token, _ = _create_user()
    headers = {"Authorization": f"Bearer {token}"}

    # Enable consent with coordinates
    res1 = client.put(
        "/api/farmer/profile",
        json={
            "village": "Pano Akil",
            "farm_size_acres": 12.5,
            "preferred_language": "sd",
            "location_consent": True,
            "farm_latitude": 27.85,
            "farm_longitude": 69.11,
        },
        headers=headers,
    )
    assert res1.status_code == 200
    d1 = res1.json()
    assert d1["village"] == "Pano Akil"
    assert d1["preferred_language"] == "sd"
    assert d1["farm_latitude"] == 27.85

    # Revoke consent -> coordinates cleared
    res2 = client.put(
        "/api/farmer/profile",
        json={"location_consent": False},
        headers=headers,
    )
    assert res2.status_code == 200
    assert res2.json()["farm_latitude"] is None
    assert res2.json()["farm_longitude"] is None


def test_farm_crop_records_and_strict_access_control():
    """Farmers can manage multiple crops/fields and cannot access another farmer's records."""
    token_a, _ = _create_user()
    token_b, _ = _create_user()
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    farm_res = client.post(
        "/api/farmer/farms",
        json={"name": "Indus Farm", "district": "Sukkur, Sindh", "total_area_acres": 10.0},
        headers=headers_a,
    )
    assert farm_res.status_code == 201
    farm_id = farm_res.json()["id"]

    crop_res = client.post(
        "/api/farmer/crops",
        json={
            "farm_id": farm_id,
            "field_name": "Plot A",
            "crop_name": "Cotton",
            "cultivation_area_acres": 5.0,
            "growth_stage": "Vegetative",
        },
        headers=headers_a,
    )
    assert crop_res.status_code == 201
    crop_id = crop_res.json()["id"]

    # Farmer B cannot see or modify Farmer A's crop record
    list_b = client.get("/api/farmer/crops", headers=headers_b).json()
    assert all(c["id"] != crop_id for c in list_b["items"])

    forbidden_update = client.put(
        f"/api/farmer/crops/{crop_id}",
        json={"growth_stage": "Flowering"},
        headers=headers_b,
    )
    assert forbidden_update.status_code == 404


def test_consultation_workflow_notifications_and_access_control():
    """Verify expert listing, consultation submission, cross-farmer isolation, expert review, and notification."""
    farmer_a_token, _ = _create_user()
    farmer_b_token, _ = _create_user()
    expert_token, expert_id = _create_user(role="agronomist", verified_expert=True)

    # Verified expert appears in public expert directory
    experts_res = client.get("/api/consultations/experts").json()
    assert any(e["id"] == expert_id for e in experts_res["items"])

    # Farmer A submits consultation
    cons_res = client.post(
        "/api/consultations",
        json={
            "crop_name": "Wheat",
            "description": "Yellow stripes appearing on flag leaves after fog.",
            "assigned_expert_id": expert_id,
        },
        headers={"Authorization": f"Bearer {farmer_a_token}"},
    )
    assert cons_res.status_code == 201
    cons_id = cons_res.json()["id"]

    # Farmer B cannot view Farmer A's private consultation
    b_detail = client.get(
        f"/api/consultations/{cons_id}",
        headers={"Authorization": f"Bearer {farmer_b_token}"},
    )
    assert b_detail.status_code == 403

    # Verified expert reviews consultation
    rev_res = client.post(
        f"/api/consultations/{cons_id}/review",
        json={
            "expert_correction": "Confirmed Wheat Yellow Rust (Puccinia striiformis).",
            "expert_recommendations": ["Monitor flag leaf spread and follow local extension guidance."],
            "status": "reviewed",
        },
        headers={"Authorization": f"Bearer {expert_token}"},
    )
    assert rev_res.status_code == 200
    assert rev_res.json()["status"] == "reviewed"

    # Farmer A receives notification & timeline entry
    notif_res = client.get(
        "/api/notifications",
        headers={"Authorization": f"Bearer {farmer_a_token}"},
    ).json()
    assert notif_res["unread_count"] >= 1
    assert any(n["related_entity_id"] == cons_id for n in notif_res["items"])

    tl_res = client.get(
        "/api/farmer/timeline",
        headers={"Authorization": f"Bearer {farmer_a_token}"},
    ).json()
    assert any(t["id"] == cons_id for t in tl_res["items"])


def test_weather_forecast_disclaimer_and_whatsapp_workflows():
    """Verify weather probabilistic disclaimer and approved WhatsApp workflows."""
    irr_res = client.post(
        "/api/irrigation/advice",
        json={"crop": "Wheat", "location": "Hyderabad, Sindh"},
    )
    assert irr_res.status_code == 200
    irr_data = irr_res.json()
    assert "not guaranteed" in irr_data["forecast_disclaimer"].lower()

    wf_res = client.get("/api/whatsapp/workflows")
    assert wf_res.status_code == 200
    assert "farmer_onboarding" in wf_res.json()["workflows"]
    assert "consultation_update" in wf_res.json()["workflows"]

    hook_res = client.post(
        "/api/whatsapp/webhook",
        json={"workflow_type": "consultation_update"},
    )
    assert hook_res.status_code == 200
    assert hook_res.json()["workflow"] == "consultation_update"
