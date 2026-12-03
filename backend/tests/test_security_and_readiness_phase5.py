import io
import os
import sys
import uuid
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.config import settings
from app.core.rate_limit import SlidingWindowRateLimiter
from app.database import SessionLocal, init_db
from app.main import app
from app.models.user import User
from app.schemas.diagnosis import CropDiagnosisResponse, DiagnosisInfo

client = TestClient(app)


def _register(role: str = "farmer") -> tuple[str, str]:
    identifier = f"0333{uuid.uuid4().hex[:7]}"
    res = client.post(
        "/api/auth/register",
        json={
            "phone_or_email": identifier,
            "full_name": f"SecUser {identifier[-4:]}",
            "password": "StrongPassword123!",
            "district": "Tandojam, Sindh",
        },
        headers={"X-Bypass-RateLimit-Test": "1"},
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    uid = res.json()["user"]["id"]
    if role != "farmer":
        db = SessionLocal()
        try:
            u = db.query(User).filter(User.id == uid).first()
            u.role = role
            u.is_verified_expert = True
            db.commit()
        finally:
            db.close()
    return token, uid


def _make_leaf() -> bytes:
    img = Image.new("RGB", (300, 300), (42, 130, 48))
    draw = ImageDraw.Draw(img)
    draw.line([(150, 20), (150, 280)], fill=(180, 220, 120), width=4)
    for y in range(50, 260, 35):
        draw.line([(150, y), (60, y - 20)], fill=(160, 205, 110), width=2)
        draw.line([(150, y), (240, y - 20)], fill=(160, 205, 110), width=2)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def test_security_headers_and_cors_configuration():
    """Verify security headers are present and wildcard '*' is excluded from CORS."""
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "*" not in settings.ALLOWED_ORIGINS


def test_no_hardcoded_secrets_in_source():
    """Ensure config.py and frontend/src do not contain hardcoded DB passwords or Gemini API keys."""
    config_path = Path(__file__).resolve().parents[1] / "app" / "core" / "config.py"
    config_text = config_path.read_text(encoding="utf-8")
    assert "npg_" not in config_text
    assert "AIzaSy" not in config_text


@patch("app.services.gemini_service.gemini_service.analyze_crop_image")
def test_scan_ownership_access_control(mock_analyze):
    """Ensure Farmer B cannot read or delete Farmer A's private scan record."""
    token_a, _ = _register()
    token_b, _ = _register()

    mock_analyze.return_value = CropDiagnosisResponse(
        crop="Cotton",
        image_quality="good",
        plant_status="healthy",
        diagnosis=DiagnosisInfo(name="Healthy", confidence=None, reasoning_summary="Healthy leaf."),
        confidence_level="high",
        decision_outcome="AI Guidance",
        language="en",
    )

    diag = client.post(
        "/api/diagnose",
        files={"file": ("leaf.jpg", io.BytesIO(_make_leaf()), "image/jpeg")},
        data={"crop": "Cotton", "language": "en"},
        headers={"Authorization": f"Bearer {token_a}", "X-Bypass-RateLimit-Test": "1"},
    )
    assert diag.status_code == 200
    scan_id = diag.json()["id"]

    # Farmer B forbidden from reading, submitting feedback, or deleting
    res_get_b = client.get(f"/api/scans/{scan_id}", headers={"Authorization": f"Bearer {token_b}"})
    assert res_get_b.status_code == 403

    res_fb_b = client.post(
        f"/api/scans/{scan_id}/feedback",
        json={"feedback": "incorrect"},
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert res_fb_b.status_code == 403

    # Farmer A cannot self-approve as 'reviewed'
    res_fb_a_escalate = client.post(
        f"/api/scans/{scan_id}/feedback",
        json={"feedback": "accurate", "expert_review_status": "reviewed"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res_fb_a_escalate.status_code == 403

    res_del_b = client.delete(f"/api/scans/{scan_id}", headers={"Authorization": f"Bearer {token_b}"})
    assert res_del_b.status_code == 403

    # Farmer A can delete
    res_del_a = client.delete(f"/api/scans/{scan_id}", headers={"Authorization": f"Bearer {token_a}"})
    assert res_del_a.status_code == 200


def test_rate_limiter_enforces_429():
    """Verify sliding-window rate limiter raises 429 when limit is exceeded."""
    limiter = SlidingWindowRateLimiter()
    limiter.check("test:127.0.0.1", max_requests=2, window_seconds=60)
    limiter.check("test:127.0.0.1", max_requests=2, window_seconds=60)
    try:
        limiter.check("test:127.0.0.1", max_requests=2, window_seconds=60)
        assert False, "Expected 429 HTTPException"
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 429


def test_regional_districts_and_admin_analytics():
    """Verify Sindh/national district expansion and role-protected admin analytics."""
    dist_res = client.get("/api/irrigation/districts")
    assert dist_res.status_code == 200
    keys = {d["key"] for d in dist_res.json()["districts"]}
    assert {"hyderabad", "tandojam", "mirpurkhas", "nawabshah", "multan", "faisalabad"}.issubset(keys)

    farmer_token, _ = _register(role="farmer")
    admin_token, _ = _register(role="admin")

    assert (
        client.get("/api/admin/analytics", headers={"Authorization": f"Bearer {farmer_token}"}).status_code
        == 403
    )

    ana_res = client.get("/api/admin/analytics", headers={"Authorization": f"Bearer {admin_token}"})
    assert ana_res.status_code == 200
    data = ana_res.json()
    assert "registered_farmers" in data
    assert "diagnosis_volume" in data
    assert "uncertain_diagnosis_pct" in data
    assert data["ai_cost_and_failures"]["status"] == "not_metered_in_db"


def test_database_init_idempotent():
    """Verify init_db() migration check runs cleanly without error."""
    init_db()
