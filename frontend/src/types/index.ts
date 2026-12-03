export interface DiagnosisInfo {
  name: string;
  confidence: number | null;
  reasoning_summary: string;
}

export interface DiagnosisContextPayload {
  district?: string;
  crop_age?: string;
  growth_stage?: string;
  affected_part?: string;
  symptoms_duration?: string;
  is_spreading?: string;
  recent_weather_irrigation?: string;
}

export interface CropDiagnosisResponse {
  id?: string;
  crop: string;
  image_quality: string;
  plant_status: string;
  diagnosis: DiagnosisInfo;
  symptoms: string[];
  possible_causes: string[];
  alternative_causes?: string[];
  recommended_actions: string[];
  prevention: string[];
  urgency: 'low' | 'moderate' | 'high' | 'critical' | string;
  confidence_level?: 'high' | 'moderate' | 'low' | 'uncertain' | string;
  decision_outcome?: 'AI Guidance' | 'Expert Reviewed' | 'Uncertain';
  expert_review_needed?: boolean;
  expert_review_status?: 'not_required' | 'pending_review' | 'reviewed' | string;
  additional_info_needed?: string[];
  context_used?: DiagnosisContextPayload | null;
  farmer_feedback?: 'accurate' | 'incorrect' | 'partially_accurate' | string | null;
  farmer_feedback_note?: string | null;
  knowledge_verified?: boolean;
  knowledge_status?: 'expert_verified' | 'ai_generated_unverified' | 'conflicting_or_outdated' | string;
  verified_references?: Array<{
    id: string;
    record_type: string;
    crop_name: string;
    common_name: string;
    scientific_name?: string | null;
    reference_source?: string | null;
    expert_reviewer?: string | null;
    verification_date?: string | null;
    verified_recommendations?: string[];
  }>;
  language: 'en' | 'ur' | 'sd' | string;
  disclaimer: string;
  image_data?: string;
  created_at?: string;
  is_mock?: boolean;
}

export interface ScanFeedbackPayload {
  feedback: 'accurate' | 'incorrect' | 'partially_accurate';
  note?: string;
}

export interface ScanFeedbackResponse {
  success: boolean;
  scan_id: string;
  farmer_feedback: string;
  farmer_feedback_note?: string | null;
  expert_review_status: string;
  decision_outcome: string;
  message: string;
}

export interface ScanListItem {
  id: string;
  crop: string;
  plant_status: string;
  diagnosis_name: string | null;
  confidence: number | null;
  confidence_level?: string | null;
  decision_outcome?: string | null;
  expert_review_needed?: boolean | null;
  expert_review_status?: string | null;
  farmer_feedback?: string | null;
  analysis_summary: string | null;
  urgency: string;
  created_at: string | null;
  image_data: string | null;
}

export interface ScanListResponse {
  total: number;
  items: ScanListItem[];
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface ChatRequest {
  message: string;
  history?: ChatMessage[];
  crop_context?: string;
  language?: string;
}

export interface ChatResponse {
  reply: string;
  suggested_followups: string[];
  language: string;
}

export interface IrrigationRequest {
  crop: string;
  location?: string;
  soil_type?: string;
  growth_stage?: string;
  latitude?: number;
  longitude?: number;
}

export interface IrrigationResponse {
  crop: string;
  location: string;
  soil_type: string;
  growth_stage: string;
  watering_advice: string;
  urgency: 'low' | 'normal' | 'high' | 'hold';
  soil_moisture_estimate: string;
  weather_summary?: {
    temperature_c?: number;
    relative_humidity_pct?: number;
    precipitation_mm?: number;
    wind_speed_kmh?: number;
    soil_moisture_pct?: number;
    time?: string;
  };
  forecast_3day?: Array<{
    date: string;
    temp_max_c?: number | null;
    temp_min_c?: number | null;
    precipitation_mm?: number | null;
    rain_probability_pct?: number | null;
  }>;
  crop_weather_alerts?: string[];
  forecast_disclaimer?: string;
  guidelines: string[];
  data_source: string;
}

export interface SystemHealth {
  status: string;
  service: string;
  version: string;
  database: string;
  timestamp: string;
}

export interface AiHealth {
  ai_service: string;
  model: string;
  is_configured: boolean;
  status: 'ready' | 'configuration_required';
  instructions: string;
}

export interface UserProfile {
  id: string;
  phone_or_email: string;
  full_name: string;
  district: string;
  village?: string | null;
  farm_size_acres?: number | null;
  preferred_language?: string;
  location_consent?: boolean;
  notification_consent?: boolean;
  role?: string;
  is_verified_expert?: boolean;
  subscription_tier?: 'free' | 'pro_monthly' | 'kisan_season_pass';
  is_pro?: boolean;
  scans_used?: number;
  monthly_limit?: number;
  scans_remaining?: number | string;
  subscription_expires_at?: string;
  created_at?: string;
}

export interface SubscriptionPlan {
  id: string;
  name: string;
  urdu_name: string;
  price_pkr: number;
  duration: string;
  scans_limit: string;
  features: string[];
  badge?: string;
}

export interface SubscribePaymentRequest {
  plan_id: string;
  payment_gateway: string;
  account_number?: string;
}

export interface SubscribePaymentResponse {
  success: boolean;
  message: string;
  transaction_id: string;
  plan_id: string;
  amount_pkr: number;
  subscription_expires_at?: string;
  user_summary: UserProfile;
}

export interface DosageCalculatorRequest {
  crop: string;
  disease_or_problem: string;
  land_size: number;
  land_unit?: string;
}

export interface DosageCalculatorResponse {
  available?: boolean;
  safety_status?: string;
  message?: string;
  crop: string;
  problem: string;
  land_size_acres: number;
  chemical_active: string;
  formulation?: string | null;
  product_trade_name: string;
  recommended_partner: string;
  registration_number?: string | null;
  registration_verified?: boolean;
  required_quantity_liters: number;
  water_volume_liters: number;
  sprayer_tanks_20l: number;
  estimated_spray_cost_pkr: number;
  application_method?: string | null;
  ppe_requirements?: string[];
  pre_harvest_interval_days?: number | null;
  re_entry_interval_hours?: number | null;
  reference_source?: string | null;
  verification_date?: string | null;
  instructions: string[];
}

export interface DealerInfo {
  id: string;
  name: string;
  partner_brand: string;
  district: string;
  address: string;
  phone: string;
  whatsapp: string;
  verified: boolean;
  specialties: string[];
  rating: number;
}

export interface LeadConnectRequest {
  dealer_id: string;
  crop: string;
  disease_name: string;
  chemical_prescribed?: string;
}

export interface LeadConnectResponse {
  success: boolean;
  lead_id: string;
  dealer_name: string;
  whatsapp_url: string;
  phone: string;
  message: string;
}

export interface EnterpriseAssessmentRequest {
  farmer_name: string;
  farmer_phone: string;
  district: string;
  crop: string;
  field_size_acres: number;
  observed_disease?: string;
  severity?: string;
  loan_requested_pkr?: number;
}

export interface EnterpriseAssessmentResponse {
  certificate_id: string;
  farmer_name: string;
  district: string;
  crop: string;
  field_risk_index_pct: number;
  crop_health_grade: string;
  loan_eligibility_recommendation: string;
  loss_probability_pct: number;
  verification_hash: string;
  timestamp: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserProfile;
}

export interface LoginPayload {
  phone_or_email: string;
  password: string;
}

export interface RegisterPayload {
  phone_or_email: string;
  full_name: string;
  password: string;
  district?: string;
}
