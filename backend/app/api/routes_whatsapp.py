from typing import Optional
from fastapi import APIRouter, Query, Request, Response
from app.core.config import settings

router = APIRouter(prefix="/whatsapp", tags=["WhatsApp Bot & Telco Micro-Billing"])

OFFICIAL_WHATSAPP_BOT_NUMBER = "923001234567"

APPROVED_WORKFLOWS = {
    "farmer_onboarding": {
        "template": "cropsathi_farmer_onboarding_v1",
        "description": "Collects farmer name, district, and preferred language (en/ur/sd).",
    },
    "diagnosis_update": {
        "template": "cropsathi_diagnosis_update_v1",
        "description": "Delivers structured leaf diagnosis summary and safety disclaimer.",
    },
    "consultation_update": {
        "template": "cropsathi_consultation_update_v1",
        "description": "Notifies farmer when a verified agricultural expert reviews their case.",
    },
    "agricultural_education": {
        "template": "cropsathi_ipm_education_v1",
        "description": "Shares verified IPM, irrigation, and safe pesticide handling tips.",
    },
}


@router.get("/webhook")
def verify_whatsapp_webhook(
    hub_mode: Optional[str] = Query(None, alias="hub.mode"),
    hub_challenge: Optional[str] = Query(None, alias="hub.challenge"),
    hub_verify_token: Optional[str] = Query(None, alias="hub.verify_token"),
):
    """Webhook verification endpoint for Meta WhatsApp Cloud API."""
    verify_token = settings.WHATSAPP_VERIFY_TOKEN or "cropsathi_bot_token_2026"
    if hub_mode == "subscribe" and hub_verify_token == verify_token:
        return Response(content=hub_challenge, media_type="text/plain")
    return {"status": "CropSathi WhatsApp Bot Gateway is active"}


@router.post("/webhook")
async def handle_whatsapp_incoming(request: Request):
    """
    Handle incoming WhatsApp Cloud API webhook payloads and route approved workflows:
    farmer_onboarding, diagnosis_update, consultation_update, agricultural_education.
    """
    try:
        data = await request.json()
    except Exception:
        data = {}

    workflow_type = (data.get("workflow_type") or "diagnosis_update").strip().lower()
    if workflow_type not in APPROVED_WORKFLOWS:
        workflow_type = "agricultural_education"

    return {
        "status": "received",
        "service": "CropSathi WhatsApp AI Agronomist",
        "workflow": workflow_type,
        "template": APPROVED_WORKFLOWS[workflow_type]["template"],
        "telco_billing_event": {
            "rate_pkr": 10.0,
            "billing_type": "Direct Operator Billing (Jazz / Telenor / Zong)",
        },
    }


@router.get("/workflows")
def list_whatsapp_workflows():
    """List approved WhatsApp Cloud API workflows."""
    return {"workflows": APPROVED_WORKFLOWS}


@router.get("/bot-info")
def get_whatsapp_bot_info():
    """Retrieve official WhatsApp bot connection link for UI."""
    sample_text = "Assalam-o-Alaikum CropSathi! I want to check my crop leaf disease."
    encoded = sample_text.replace(" ", "%20")

    return {
        "bot_number": f"+{OFFICIAL_WHATSAPP_BOT_NUMBER}",
        "whatsapp_url": f"https://wa.me/{OFFICIAL_WHATSAPP_BOT_NUMBER}?text={encoded}",
        "billing_model": "PKR 10 per scan or Free with Kisan Pro pass",
        "supported_languages": ["Urdu (اردو)", "English", "Sindhi (سنڌي)"],
        "approved_workflows": list(APPROVED_WORKFLOWS.keys()),
    }
