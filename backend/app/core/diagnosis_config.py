"""
Configurable decision and image-quality thresholds for CropSathi AI Diagnosis Engine.

IMPORTANT: Confidence and quality thresholds are currently uncalibrated heuristics.
They are designed to be calibrated later against an expert-labelled dataset of
local Pakistani crop images (Cotton, Wheat, Rice, Sugarcane, Tomato, etc.).
"""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class DiagnosisThresholds:
    # Calibration metadata
    calibration_status: str = "uncalibrated_heuristic"

    # Local image quality thresholds (pure PIL heuristics)
    min_width_px: int = 50
    min_height_px: int = 50
    recommended_min_dim_px: int = 224
    min_brightness: float = 32.0       # Below this -> low-light
    max_brightness: float = 238.0      # Above this -> overexposed
    min_edge_sharpness: float = 4.5    # Mean edge energy on non-flat images
    min_plant_pixel_ratio: float = 0.04  # Minimum greenish/foliage-like ratio

    # Decision outcome thresholds (to be calibrated with local validation set)
    ai_guidance_min_confidence: float = 0.70
    expert_review_below_confidence: float = 0.50


DIAGNOSIS_THRESHOLDS = DiagnosisThresholds()


def resolve_decision_outcome(
    plant_status: str,
    image_quality: str,
    confidence_level: str,
    confidence_score: Optional[float] = None,
    expert_review_needed: bool = False,
) -> tuple[str, bool, str]:
    """
    Map diagnostic signals into one of three explicit outcomes:
      - "AI Guidance"
      - "Expert Reviewed"
      - "Uncertain"

    Returns: (decision_outcome, expert_review_needed, expert_review_status)
    """
    status_norm = (plant_status or "unclear").lower().strip()
    quality_norm = (image_quality or "good").lower().strip()
    conf_norm = (confidence_level or "uncertain").lower().strip()

    # Unsuitable or unclear images always yield "Uncertain"
    if status_norm in ("unclear", "unsupported") or quality_norm in ("blurry", "low", "unclear", "too_distant", "insufficient_detail", "no_plant"):
        return "Uncertain", True, "pending_review"

    # Explicit low/uncertain confidence yields "Uncertain"
    if conf_norm in ("uncertain", "low"):
        return "Uncertain", True, "pending_review"

    if confidence_score is not None and confidence_score < DIAGNOSIS_THRESHOLDS.expert_review_below_confidence:
        return "Uncertain", True, "pending_review"

    if expert_review_needed:
        return "Uncertain", True, "pending_review"

    return "AI Guidance", False, "not_required"
