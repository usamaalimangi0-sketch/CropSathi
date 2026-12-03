# app.services.gemini_service
import json
import re
from typing import Optional, List, Dict, Any
from fastapi import HTTPException, status
from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import ValidationError

from app.core.config import settings
from app.core.diagnosis_config import resolve_decision_outcome
from app.core.logging import logger
from app.schemas.diagnosis import CropDiagnosisResponse, DiagnosisContext, DiagnosisInfo
from app.schemas.chat import ChatMessage, ChatResponse

HINDI_TO_URDU_MAP = {
    'स्थानीय': 'مقامی',
    'उपाय': 'تدابیر',
    'किसान': 'کسان',
    'खेत': 'کھیت',
    'पौधे': 'پودے',
    'रोग': 'بیماری',
    'इलाज': 'علاج',
    'सलाह': 'مشورہ',
    'कृषि': 'زرعی',
    'दवा': 'دوا',
    'दवाएं': 'ادویات',
    'कीटनाशक': 'کیڑے مار ادویات',
    'खाद': 'کھاد',
    'लक्षण': 'علامات',
    'कारण': 'وجوہات',
    'रोकथाम': 'روک تھام',
}

def sanitize_text(text: str) -> str:
    """Sanitize Urdu text to eliminate Hindi Devanagari script leaks and unrendered asterisks."""
    if not isinstance(text, str):
        return text
    # 1. Replace known Hindi vocabulary with Urdu equivalent
    for hi, ur in HINDI_TO_URDU_MAP.items():
        text = text.replace(hi, ur)
    # 2. Strip any remaining Devanagari Unicode characters (\u0900-\u097F)
    text = re.sub(r'[\u0900-\u097F]+', '', text)
    # 3. Strip markdown asterisks that create unprofessional raw '*' artifacts in UI
    text = text.replace('**', '').replace('*', '')
    # 4. Clean extra whitespace
    text = re.sub(r'\s{2,}', ' ', text).strip()
    return text

def sanitize_data(data: Any) -> Any:
    """Recursively clean dictionaries, lists, and strings from Hindi/Devanagari characters."""
    if isinstance(data, dict):
        return {k: sanitize_data(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [sanitize_data(item) for item in data]
    elif isinstance(data, str):
        return sanitize_text(data)
    return data

class GeminiService:
    def __init__(self):
        self._client: Optional[genai.Client] = None
        self._init_client()

    def _init_client(self):
        if settings.is_gemini_configured():
            try:
                self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
                logger.info(f"Gemini Client initialized with model {settings.GEMINI_MODEL}")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini Client: {e}")
                self._client = None
        else:
            self._client = None
            logger.warning("Gemini API key is not configured. Set GEMINI_API_KEY in backend/.env")

    def get_client(self) -> genai.Client:
        # Re-check in case .env was updated at runtime
        if self._client is None and settings.is_gemini_configured():
            self._init_client()
        if self._client is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI_SERVICE_UNAVAILABLE: Gemini API key is not configured. Please add GEMINI_API_KEY in backend/.env to enable real AI diagnosis."
            )
        return self._client

    def _clean_json_text(self, text: str) -> str:
        """Strip markdown code fence if model wrapped output in ```json ... ```"""
        text = text.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        return text

    def _build_uncertain_fallback(
        self,
        crop_type: Optional[str],
        language: str,
        reason: str,
        image_quality: str = "unclear",
        plant_status: str = "unclear",
        additional_info: Optional[List[str]] = None,
    ) -> CropDiagnosisResponse:
        """Return a safe, structured Uncertain response when AI output is invalid or image is unsuitable."""
        return CropDiagnosisResponse(
            crop=crop_type or "Unknown Crop",
            image_quality=image_quality,
            plant_status=plant_status,
            diagnosis=DiagnosisInfo(
                name="Uncertain — Verification Needed",
                confidence=None,
                reasoning_summary=reason,
            ),
            symptoms=[],
            possible_causes=[],
            alternative_causes=[],
            recommended_actions=[
                "Retake a well-lit, sharp close-up photograph of a single affected leaf.",
                "Include both healthy and affected leaf margins in natural daylight.",
                "Consult a local agricultural extension officer if symptoms are spreading rapidly.",
            ],
            prevention=[
                "Monitor neighboring plants daily for progression of spots, curling, or pests."
            ],
            urgency="moderate",
            confidence_level="uncertain",
            decision_outcome="Uncertain",
            expert_review_needed=True,
            expert_review_status="pending_review",
            additional_info_needed=additional_info
            or [
                "A sharper, closer photograph of the affected leaf in natural daylight",
                "Crop growth stage and whether symptoms are spreading across the field",
            ],
            language=language,
        )

    def analyze_crop_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        crop_type: Optional[str] = None,
        symptoms_note: Optional[str] = None,
        language: str = "en",
        context: Optional[DiagnosisContext] = None,
    ) -> CropDiagnosisResponse:
        """
        Sends actual image and agronomic context to Google Gemini vision model and
        returns a validated, uncertainty-aware CropDiagnosisResponse.
        """
        client = self.get_client()

        lang_prompt = {
            "en": "Respond strictly in clear agronomic English.",
            "ur": (
                "CRITICAL LANGUAGE RULE FOR URDU: Output MUST be 100% pure authentic Pakistani Urdu in standard Urdu/Nastaliq Arabic script (اردو). "
                "STRICTLY FORBIDDEN: Do NOT include ANY Hindi words or Devanagari script characters (e.g. NEVER write 'स्थानीय', 'उपाय', 'कृषि'). "
                "Always use standard Urdu terms: 'مقامی' for local, 'احتیاطی تدابیر' for measures, 'زرعی ماہر' for agronomist."
            ),
            "sd": "Respond in clear, natural Sindhi (سنڌي) using standard Perso-Arabic Sindhi script.",
        }.get(language, "Respond in English.")

        context_lines = [
            f"- Stated crop: {crop_type or 'Not specified'}",
            f"- Observed symptoms note: {symptoms_note or 'None provided'}",
        ]
        if context:
            if context.district:
                context_lines.append(f"- District: {context.district}")
            if context.crop_age:
                context_lines.append(f"- Crop age: {context.crop_age}")
            if context.growth_stage:
                context_lines.append(f"- Growth stage: {context.growth_stage}")
            if context.affected_part:
                context_lines.append(f"- Affected plant part: {context.affected_part}")
            if context.symptoms_duration:
                context_lines.append(f"- Symptoms duration: {context.symptoms_duration}")
            if context.is_spreading:
                context_lines.append(f"- Spreading across field: {context.is_spreading}")
            if context.recent_weather_irrigation:
                context_lines.append(f"- Recent weather / irrigation: {context.recent_weather_irrigation}")
        context_block = "\n".join(context_lines)

        system_instruction = f"""
You are CropSathi AI, an expert agricultural pathologist and agronomist specializing in Pakistani crop health (including Wheat, Rice, Cotton, Sugarcane, Maize, Tomato, Chilli, Mango, Citrus, Onion, Potato, etc.).

FIRST, EVALUATE IMAGE SUITABILITY:
Check whether the photo is suitable for diagnosis. Reject/flag unsuitable images rather than guessing:
- "blurry": out of focus or motion-blurred.
- "low": too dark, underexposed, or washed out.
- "too_distant": whole field or distant plant where leaf detail cannot be inspected.
- "insufficient_detail": too low resolution, heavy shadow, or occluded leaf.
- "no_plant" / "unsupported": irrelevant object, person, indoor scene, soil only, or no visible plant material.
- "unclear": multiple overlapping plants/leaves causing ambiguity about which plant/symptom to diagnose.
If unsuitable, set "plant_status" to "unclear" (or "unsupported" for non-plant), "confidence_level" to "uncertain", "expert_review_needed" to true, and list exact retake instructions in "additional_info_needed".

SECOND, 10-POINT AGRONOMIC REASONING (for suitable plant images):
Analyze systematically:
1. Crop identity (verify against user-stated crop).
2. Visible symptoms (pattern, distribution, severity).
3. Leaf discoloration (interveinal chlorosis, general yellowing, purpling, scorching).
4. Spots and lesions (shape, concentric rings, water-soaked margins, fungal pustules/powder).
5. Insect damage (chewing holes, leaf mining, stippling, honeydew, whiteflies, aphids, mites).
6. Leaf deformation (upward/downward curling, cupping, vein thickening, mosaic crinkling).
7. Growth-stage context (seedling vs vegetative vs flowering vs maturity).
8. Possible nutrient deficiencies (Nitrogen, Phosphorus, Potassium, Zinc, Iron, Magnesium).
9. Environmental / abiotic stress (heatwave, drought, waterlogging, salinity, pesticide/fertilizer burn).
10. Potential diseases and pests (fungal, bacterial, viral, or arthropod).

CRITICAL RULES:
- Do NOT assume every damaged leaf has an infectious disease; consider nutrient deficiencies, insect feeding, and abiotic stress equally.
- Do NOT invent numeric confidence percentages. Always set "confidence": null (the model is not calibrated).
- Use qualitative "confidence_level": "high" | "moderate" | "low" | "uncertain".
- Provide "alternative_causes" listing differential diagnoses that look similar and should be ruled out.
- Do NOT prescribe dangerous or unverified chemical mixtures. Emphasize Integrated Pest Management (IPM), field scouting, and consulting local agricultural extension workers.
- {lang_prompt}

FARMER-PROVIDED CONTEXT:
{context_block}

Return a single valid JSON object matching this EXACT schema:
{{
  "crop": "<detected or stated crop name>",
  "image_quality": "<good | blurry | low | too_distant | insufficient_detail | no_plant | unclear>",
  "plant_status": "<healthy | possibly_diseased | abiotic_stress | nutrient_deficiency | pest_damage | unclear | unsupported>",
  "diagnosis": {{
    "name": "<Suspected condition name, 'Healthy', or 'Uncertain — Retake Needed'>",
    "confidence": null,
    "reasoning_summary": "<Objective visible evidence covering discoloration, lesions, pests, deformation, and context>"
  }},
  "symptoms": ["<list of observed visual symptoms>"],
  "possible_causes": ["<primary biological, nutrient, pest, or environmental causes>"],
  "alternative_causes": ["<differential/alternative possibilities that look similar>"],
  "recommended_actions": ["<prioritized, safe, practical next steps>"],
  "prevention": ["<preventive cultural and IPM practices>"],
  "urgency": "<low | moderate | high | critical>",
  "confidence_level": "<high | moderate | low | uncertain>",
  "expert_review_needed": false,
  "additional_info_needed": ["<specific photo angles or field details needed if uncertain; empty list if clear>"],
  "language": "{language}",
  "disclaimer": "AI-generated diagnostic guidance for educational and decision support (uncalibrated model). Please verify critical or uncertain crop conditions with a certified local agronomist before applying chemical treatments."
}}
"""

        raw_text = ""
        try:
            import io
            from PIL import Image
            pil_img = Image.open(io.BytesIO(image_bytes))

            prompt_contents = [
                pil_img,
                f"Inspect this crop photograph and provide your structured agronomic assessment in {language} language."
            ]

            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt_contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    temperature=0.2,
                )
            )

            if not response.text:
                logger.warning("Gemini returned an empty response; returning safe Uncertain fallback.")
                return self._build_uncertain_fallback(
                    crop_type=crop_type,
                    language=language,
                    reason="The AI vision service returned an empty response. Please try again or consult a local agronomist.",
                )

            raw_text = response.text
            clean_json = self._clean_json_text(raw_text)
            parsed_data = json.loads(clean_json)
            if not isinstance(parsed_data, dict):
                raise ValueError("AI output JSON is not an object.")

            parsed_data = sanitize_data(parsed_data)

            # Defensive normalization
            if isinstance(parsed_data.get("diagnosis"), dict):
                diag = parsed_data["diagnosis"]
                diag["confidence"] = None  # Never trust uncalibrated LLM numbers
                if not diag.get("reasoning_summary"):
                    diag["reasoning_summary"] = (
                        diag.get("reasoning")
                        or diag.get("summary")
                        or diag.get("evidence")
                        or diag.get("explanation")
                        or diag.get("description")
                        or "Visual symptoms inspected."
                    )
            else:
                parsed_data["diagnosis"] = {
                    "name": "Uncertain — Verification Needed",
                    "confidence": None,
                    "reasoning_summary": "Structured diagnosis block was missing from AI output.",
                }

            # Enforce deterministic decision outcome from thresholds
            outcome, needs_review, review_status = resolve_decision_outcome(
                plant_status=parsed_data.get("plant_status", "unclear"),
                image_quality=parsed_data.get("image_quality", "unclear"),
                confidence_level=parsed_data.get("confidence_level", "uncertain"),
                confidence_score=parsed_data["diagnosis"].get("confidence"),
                expert_review_needed=bool(parsed_data.get("expert_review_needed", False)),
            )
            parsed_data["decision_outcome"] = outcome
            parsed_data["expert_review_needed"] = needs_review
            parsed_data["expert_review_status"] = review_status

            diagnosis_obj = CropDiagnosisResponse(**parsed_data)
            return diagnosis_obj

        except (json.JSONDecodeError, ValidationError, ValueError) as parse_err:
            logger.error(f"Invalid AI response handled safely: {parse_err}. Raw: {raw_text[:400]}")
            return self._build_uncertain_fallback(
                crop_type=crop_type,
                language=language,
                reason="The AI returned an invalid or incomplete response structure. No diagnosis was guessed.",
            )
        except APIError as ae:
            logger.error(f"Gemini API Error: {ae}")
            err_str = str(ae)
            if "RESOURCE_EXHAUSTED" in err_str or "429" in err_str:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="AI_RATE_LIMITED: Gemini API rate limit or quota exceeded. Please wait a moment and try again."
                )
            if "PERMISSION_DENIED" in err_str or "403" in err_str:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Gemini API Key Permission Denied: The current API key does not have the Gemini API free tier enabled (free tier is not available for this project/account). Please get a free API key from https://aistudio.google.com/app/apikey (choose 'Create API key in new project')."
                )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"AI_SERVICE_UNAVAILABLE: Gemini API error: {err_str}"
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Unexpected error in analyze_crop_image: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"AI_PROCESSING_ERROR: Failed to analyze image: {str(e)}"
            )

    def chat_assistant(
        self,
        message: str,
        history: List[ChatMessage],
        crop_context: Optional[str] = None,
        language: str = "en"
    ) -> ChatResponse:
        """
        Conversational agriculture expert answering farmer questions in English or Urdu.
        """
        client = self.get_client()

        lang_instruction = {
            "en": "Respond in clear, accessible English.",
            "ur": (
                "CRITICAL: Respond STRICTLY in pure Pakistani Urdu in standard Urdu/Nastaliq script (اردو). "
                "DO NOT use ANY Hindi words or Devanagari script (like 'स्थानीय', 'उपाय'). Always use standard Urdu ('مقامی', 'تدابیر')."
            ),
            "sd": "Respond in clear, natural Sindhi (سنڌي) using standard Perso-Arabic Sindhi script.",
        }.get(language, "Respond in clear English.")

        system_instruction = f"""
You are CropSathi AI Farming Assistant, a friendly, knowledgeable agronomist dedicated to assisting Pakistani farmers with practical agricultural guidance.

GUIDELINES:
1. Focus strictly on agriculture, agronomy, soil health, crop diseases, pest management, irrigation, fertilizers, weather adaptation, and best harvesting practices in Pakistan (Punjab, Sindh, Khyber Pakhtunkhwa, Balochistan, Gilgit-Baltistan).
2. If the user asks something completely unrelated to agriculture or rural livelihood, politely redirect them back to farming topics.
3. Context: Current crop context is '{crop_context or 'General farming'}'.
4. Never invent specific toxic pesticide doses or unregulated chemical recipes. Always advise following registered bottle labels, protective gear, and local extension service advice.
5. {lang_instruction}
6. Always include 2 or 3 brief, relevant follow-up questions at the end to guide the farmer.

Output JSON format:
{{
  "reply": "<Your practical response in the requested language>",
  "suggested_followups": ["<Follow-up question 1>", "<Follow-up question 2>", "<Follow-up question 3>"],
  "language": "{language}"
}}
"""

        # Build turn contents
        contents = []
        for turn in history[-6:]:  # last 6 turns for context
            role_label = "user" if turn.role == "user" else "model"
            contents.append(f"{role_label.upper()}: {turn.content}")

        contents.append(f"USER: {message}")

        try:
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    temperature=0.3
                )
            )

            if not response.text:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Empty response from AI assistant."
                )

            clean_json = self._clean_json_text(response.text)
            data = json.loads(clean_json)
            data = sanitize_data(data)
            return ChatResponse(
                reply=data.get("reply", response.text),
                suggested_followups=data.get("suggested_followups", []),
                language=language
            )

        except APIError as ae:
            logger.error(f"Gemini API Error in chat: {ae}")
            err_str = str(ae)
            if "PERMISSION_DENIED" in err_str or "403" in err_str:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Gemini API Key Permission Denied: Please generate a free API key from https://aistudio.google.com/app/apikey (choose 'Create API key in new project')."
                )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"AI_SERVICE_UNAVAILABLE: {err_str}"
            )
        except Exception as e:
            logger.error(f"Chat assistant error: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error processing question: {str(e)}"
            )

gemini_service = GeminiService()
