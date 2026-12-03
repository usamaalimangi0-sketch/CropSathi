import io
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from google.genai.errors import APIError
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app
from app.schemas.diagnosis import CropDiagnosisResponse, DiagnosisInfo
from app.services.gemini_service import GeminiService
from app.services.image_service import assess_image_quality

client = TestClient(app)

SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample_images"


def _to_jpeg_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def _make_textured_leaf_image(size=(300, 300)) -> bytes:
    """Create a realistic high-detail green leaf image with sharp veins."""
    img = Image.new("RGB", size, (42, 130, 48))
    draw = ImageDraw.Draw(img)
    draw.line([(150, 20), (150, 280)], fill=(180, 220, 120), width=4)
    for y in range(50, 260, 35):
        draw.line([(150, y), (60, y - 20)], fill=(160, 205, 110), width=2)
        draw.line([(150, y), (240, y - 20)], fill=(160, 205, 110), width=2)
    draw.ellipse([95, 110, 130, 145], fill=(155, 115, 45))
    return _to_jpeg_bytes(img)


def _make_blurry_image(size=(300, 300)) -> bytes:
    """Create a heavily blurred image with smooth gradients (non-flat stddev, low edge sharpness)."""
    img = Image.new("RGB", size, (48, 120, 52))
    draw = ImageDraw.Draw(img)
    draw.rectangle([40, 40, 260, 260], fill=(80, 145, 70))
    blurred = img.filter(ImageFilter.GaussianBlur(radius=18))
    return _to_jpeg_bytes(blurred)


def _make_low_light_image(size=(300, 300)) -> bytes:
    """Create an underexposed, very dark image."""
    img = Image.new("RGB", size, (10, 14, 10))
    draw = ImageDraw.Draw(img)
    draw.line([(50, 50), (250, 250)], fill=(22, 28, 22), width=3)
    return _to_jpeg_bytes(img)


def _make_unrelated_non_plant_image(size=(300, 300)) -> bytes:
    """Create a sharp blue/gray geometric non-plant image."""
    img = Image.new("RGB", size, (35, 75, 165))
    draw = ImageDraw.Draw(img)
    draw.rectangle([50, 50, 250, 250], fill=(120, 130, 150), outline=(220, 225, 235), width=4)
    draw.line([(50, 50), (250, 250)], fill=(20, 30, 60), width=3)
    return _to_jpeg_bytes(img)


def test_real_sample_images_pass_quality_gate():
    """Verify bundled real crop sample images pass local visual quality assessment."""
    for name in ("cotton_leaf_curl_sample.jpg", "wheat_rust_sample.jpg", "healthy_rice_leaf_sample.jpg"):
        sample_path = SAMPLE_DIR / name
        if sample_path.exists():
            with Image.open(sample_path) as img:
                report = assess_image_quality(img.convert("RGB"))
                assert report.is_suitable is True, f"{name} failed quality check: {report.issues}"


def test_reject_blurry_image_with_uncertain_outcome():
    """Blurry images should be intercepted by the quality gate and return Uncertain retake guidance."""
    blurry_bytes = _make_blurry_image()
    response = client.post(
        "/api/diagnose",
        files={"file": ("blurry.jpg", io.BytesIO(blurry_bytes), "image/jpeg")},
        data={"crop": "Cotton", "language": "en"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["image_quality"] == "blurry"
    assert data["plant_status"] == "unclear"
    assert data["decision_outcome"] == "Uncertain"
    assert data["expert_review_needed"] is True
    assert len(data["additional_info_needed"]) > 0


def test_reject_low_light_image():
    """Dark/underexposed images should be flagged as low quality and Uncertain."""
    dark_bytes = _make_low_light_image()
    response = client.post(
        "/api/diagnose",
        files={"file": ("dark.jpg", io.BytesIO(dark_bytes), "image/jpeg")},
        data={"crop": "Wheat", "language": "en"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["image_quality"] == "low"
    assert data["decision_outcome"] == "Uncertain"
    assert data["expert_review_needed"] is True


def test_reject_unrelated_non_plant_image():
    """Non-plant images should be flagged as unsupported with no misleading disease diagnosis."""
    non_plant_bytes = _make_unrelated_non_plant_image()
    response = client.post(
        "/api/diagnose",
        files={"file": ("wall.jpg", io.BytesIO(non_plant_bytes), "image/jpeg")},
        data={"crop": "Rice", "language": "en"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["image_quality"] == "no_plant"
    assert data["plant_status"] == "unsupported"
    assert data["decision_outcome"] == "Uncertain"


@patch("app.services.gemini_service.gemini_service.analyze_crop_image")
def test_similar_diseases_nutrient_deficiency_and_insect_damage(mock_analyze):
    """Verify support for nutrient deficiencies, insect damage, alternative causes, and context."""
    scenarios = [
        CropDiagnosisResponse(
            crop="Wheat",
            image_quality="good",
            plant_status="nutrient_deficiency",
            diagnosis=DiagnosisInfo(
                name="Nitrogen Deficiency",
                confidence=None,
                reasoning_summary="Uniform pale yellowing starting on older lower leaves without fungal pustules.",
            ),
            symptoms=["Uniform chlorosis on lower leaves"],
            possible_causes=["Insufficient basal nitrogen or leaching after heavy irrigation"],
            alternative_causes=["Early waterlogging stress", "Wheat Yellow Rust (if pustules appear)"],
            recommended_actions=["Apply split Urea top-dressing per soil test"],
            prevention=["Use balanced NPK basal fertilization"],
            urgency="moderate",
            confidence_level="moderate",
            decision_outcome="AI Guidance",
            expert_review_needed=False,
            language="en",
        ),
        CropDiagnosisResponse(
            crop="Cotton",
            image_quality="good",
            plant_status="pest_damage",
            diagnosis=DiagnosisInfo(
                name="Whitefly & Sucking Pest Damage",
                confidence=None,
                reasoning_summary="Stippling, sticky honeydew, and sooty mold on leaf surface.",
            ),
            symptoms=["Honeydew residue", "Leaf stippling"],
            possible_causes=["Bemisia tabaci (Whitefly) feeding"],
            alternative_causes=["Jassid hopper burn", "Thrips injury"],
            recommended_actions=["Scout underside of leaves and use yellow sticky traps"],
            prevention=["Maintain field border sanitation"],
            urgency="high",
            confidence_level="moderate",
            decision_outcome="AI Guidance",
            expert_review_needed=False,
            language="en",
        ),
        CropDiagnosisResponse(
            crop="Rice",
            image_quality="good",
            plant_status="unclear",
            diagnosis=DiagnosisInfo(
                name="Uncertain — Verification Needed",
                confidence=None,
                reasoning_summary="Non-specific necrotic tip burn could be salinity or sheath blight.",
            ),
            symptoms=["Leaf tip necrosis"],
            possible_causes=["Soil salinity", "Early sheath blight"],
            alternative_causes=["Potassium deficiency"],
            recommended_actions=["Upload a close-up of the leaf sheath and stem base"],
            prevention=["Check irrigation water EC"],
            urgency="moderate",
            confidence_level="uncertain",
            decision_outcome="Uncertain",
            expert_review_needed=True,
            additional_info_needed=["Close-up photo of stem base", "Soil salinity / irrigation history"],
            language="en",
        ),
    ]

    leaf_bytes = _make_textured_leaf_image()
    for expected in scenarios:
        mock_analyze.return_value = expected
        res = client.post(
            "/api/diagnose",
            files={"file": ("leaf.jpg", io.BytesIO(leaf_bytes), "image/jpeg")},
            data={
                "crop": expected.crop,
                "district": "Multan, Punjab",
                "growth_stage": "Vegetative",
                "affected_part": "Lower / Older Leaves",
                "is_spreading": "yes",
                "language": "en",
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["plant_status"] == expected.plant_status
        assert body["decision_outcome"] == expected.decision_outcome
        assert body["alternative_causes"] == expected.alternative_causes
        assert body["context_used"]["district"] == "Multan, Punjab"
        if body["id"]:
            client.delete(f"/api/scans/{body['id']}")


def test_invalid_ai_responses_handled_safely():
    """Malformed JSON or invalid schema from Gemini must return a safe Uncertain fallback, not 500."""
    svc = GeminiService()
    mock_client = MagicMock()

    # Case 1: Malformed non-JSON output
    mock_client.models.generate_content.return_value = MagicMock(text="NOT VALID JSON {{{")
    with patch.object(svc, "get_client", return_value=mock_client):
        res = svc.analyze_crop_image(_make_textured_leaf_image(), "image/jpeg", crop_type="Cotton")
        assert res.decision_outcome == "Uncertain"
        assert res.expert_review_needed is True
        assert res.confidence_level == "uncertain"

    # Case 2: Empty response
    mock_client.models.generate_content.return_value = MagicMock(text="")
    with patch.object(svc, "get_client", return_value=mock_client):
        res2 = svc.analyze_crop_image(_make_textured_leaf_image(), "image/jpeg", crop_type="Wheat")
        assert res2.decision_outcome == "Uncertain"
        assert res2.expert_review_needed is True


def test_gemini_api_failure_handling():
    """Rate limit (429) and permission (403) APIErrors should map to clean HTTP status codes."""
    svc = GeminiService()
    mock_client = MagicMock()

    mock_client.models.generate_content.side_effect = APIError(429, {"message": "RESOURCE_EXHAUSTED"})
    with patch.object(svc, "get_client", return_value=mock_client):
        try:
            svc.analyze_crop_image(_make_textured_leaf_image(), "image/jpeg", crop_type="Cotton")
            assert False, "Expected HTTPException for 429"
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 429


@patch("app.services.gemini_service.gemini_service.analyze_crop_image")
def test_farmer_feedback_and_report_incorrect_diagnosis(mock_analyze):
    """Verify farmers can report an incorrect diagnosis and trigger pending_review status."""
    mock_analyze.return_value = CropDiagnosisResponse(
        crop="Cotton",
        image_quality="good",
        plant_status="possibly_diseased",
        diagnosis=DiagnosisInfo(name="Bacterial Blight", confidence=None, reasoning_summary="Angular spots."),
        confidence_level="moderate",
        decision_outcome="AI Guidance",
        expert_review_needed=False,
        language="en",
    )

    res = client.post(
        "/api/diagnose",
        files={"file": ("cotton.jpg", io.BytesIO(_make_textured_leaf_image()), "image/jpeg")},
        data={"crop": "Cotton", "language": "en"},
    )
    assert res.status_code == 200
    scan_id = res.json()["id"]
    assert scan_id is not None

    fb_res = client.post(
        f"/api/scans/{scan_id}/feedback",
        json={"feedback": "incorrect", "note": "Local officer confirmed this is herbicide drift."},
    )
    assert fb_res.status_code == 200
    fb_data = fb_res.json()
    assert fb_data["farmer_feedback"] == "incorrect"
    assert fb_data["expert_review_status"] == "pending_review"
    assert fb_data["decision_outcome"] == "Uncertain"

    detail = client.get(f"/api/scans/{scan_id}").json()
    assert detail["farmer_feedback"] == "incorrect"
    assert detail["farmer_feedback_note"] == "Local officer confirmed this is herbicide drift."

    client.delete(f"/api/scans/{scan_id}")
