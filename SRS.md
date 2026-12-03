# Software Requirements Specification (SRS)
## CropSathi AI — Intelligent Farming Companion

**Version:** 1.0.0  
**Date:** December 3, 2026  
**Project:** CropSathi AI (`pk.cropsathi.app`)  
**Target Region:** Pakistan (Sindh, Punjab, Khyber Pakhtunkhwa, Balochistan)

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional, non-functional, interface, data, and architectural requirements for **CropSathi AI**, an AI-driven agricultural pathology, advisory, and farm-management platform built for small-to-medium scale farmers in Pakistan, agri-input dealers, and agricultural microfinance/insurance institutions.

### 1.2 Scope
CropSathi AI provides:
1. **Multimodal AI Crop Leaf Disease Diagnosis** using Google Gemini Vision AI with image integrity validation and zero-hallucination guardrails.
2. **Multilingual Conversational Farming Assistant** supporting English, Urdu (`اردو`), and Sindhi (`سنڌي`).
3. **Smart Weather-Aware Irrigation Advisor** integrating real-time agro-meteorological telemetry from Open-Meteo across 11 major Pakistani agricultural hubs.
4. **Dosage Calculator & Certified Agri-Dealer Lead Generation** calculating per-acre/kanal chemical quantities, 20L sprayer tank counts, and estimated PKR costs, connected to verified regional dealers via WhatsApp.
5. **Freemium Monetization & Local Payment Gateway Integration** supporting EasyPaisa, JazzCash, SadaPay, and debit/credit cards.
6. **Enterprise Agri-Lending & Insurance Assessment** generating verifiable crop health & risk certificates.
7. **WhatsApp Bot & Telco Micro-Billing Gateway** for low-bandwidth feature/smartphone access.
8. **Cross-Platform Delivery** as a Responsive Web App, Progressive Web App (PWA), and Android APK (via Capacitor).

### 1.3 Definitions, Acronyms, and Abbreviations
| Term | Definition |
| :--- | :--- |
| **AI** | Artificial Intelligence |
| **API** | Application Programming Interface |
| **CORS** | Cross-Origin Resource Sharing |
| **IPM** | Integrated Pest Management |
| **JWT** | JSON Web Token |
| **ORM** | Object-Relational Mapping |
| **PIL** | Python Imaging Library (Pillow) |
| **PKR** | Pakistani Rupee |
| **PWA** | Progressive Web App |
| **REST** | Representational State Transfer |
| **RH** | Relative Humidity |
| **SRS** | Software Requirements Specification |

---

## 2. Overall Description

### 2.1 Product Perspective
CropSathi AI follows a decoupled client-server architecture:
- **Frontend Client:** React 18 + TypeScript + Vite SPA styled with Tailwind CSS, packaged as a PWA (`manifest.json`, `sw.js`) and wrapped for Android using Capacitor (`@capacitor/android`).
- **Backend Service:** Python FastAPI REST API (`backend/app/main.py`) handling authentication, image processing, AI orchestration, weather telemetry, persistence, and monetization workflows.
- **Database Layer:** SQLAlchemy 2.0 ORM supporting PostgreSQL (Neon Cloud default via `DATABASE_URL`) and SQLite (`cropsathi.db` with automatic schema migration).
- **External Services:**
  - **Google Gemini Developer API** (`google-genai` SDK) for multimodal vision diagnosis and agronomy chat.
  - **Open-Meteo Forecast API** (`https://api.open-meteo.com/v1/forecast`) for live weather and soil moisture telemetry.
  - **Meta WhatsApp Cloud API** webhook integration for messaging-based crop diagnostics.

### 2.2 User Classes and Characteristics
| User Class | Description | Primary Capabilities |
| :--- | :--- | :--- |
| **Guest Farmer** | Unauthenticated user accessing the web/mobile app | Leaf diagnosis (without account quota tracking), AI chat, irrigation advice, dosage calculation, guest scan history |
| **Free Registered Farmer** | Authenticated user on `Kisan Free` tier | 3 AI leaf scans/month, saved personal scan history, weather & irrigation advice |
| **Pro Farmer** | Authenticated user on `pro_monthly` (PKR 499/mo) or `kisan_season_pass` (PKR 1,999/6 mo) | Unlimited AI leaf scans, full history, priority support, payment history |
| **Agri-Input Dealer** | Regional verified pesticide/fertilizer vendor | Receives pre-filled WhatsApp leads (`DealerLeadRecord`) from farmers |
| **Enterprise / MFI Partner** | Microfinance banks (e.g., ZTBL, HBL, Khushhali) and crop insurers | Requests crop health & risk assessment certificates via `/api/enterprise/crop-health-assessment` |

### 2.3 Operating Environment
- **Web Browsers:** Modern Chromium, Firefox, Safari (mobile and desktop).
- **Mobile OS:** Android (packaged via Capacitor 8.6.0, `appId: pk.cropsathi.app`, `CropSathi-v1.0.apk`).
- **Backend Runtime:** Python 3.10+ (FastAPI, Uvicorn), deployable via Docker (`Dockerfile`, `docker-compose.yml`), Render (`render.yaml`), or Vercel (`vercel.json`).
- **Frontend Hosting:** Static SPA hosting via Vercel (`vercel.json`), Firebase (`firebase.json`), or Nginx (`frontend/Dockerfile`).

### 2.4 Design and Implementation Constraints
- **Upload Size Limit:** Maximum image upload size is `8 MB` (`MAX_UPLOAD_SIZE_MB = 8`).
- **Image Format & Dimensions:** Only `JPEG`, `JPG`, `PNG`, and `WEBP` images with minimum dimensions of `50x50` pixels are accepted; oversized images are downscaled to max `1600x1600` pixels before AI inference and `400x400` pixels for database thumbnail storage.
- **API Key Dependency:** AI diagnosis and chat require a valid `GEMINI_API_KEY` environment variable; without it, `/api/health/ai` reports `configuration_required`.

---

## 3. System Features & Functional Requirements

### 3.1 User Authentication & Account Management (`routes_auth.py`)
- **FR-AUTH-01:** Users shall be able to register (`POST /api/auth/register`) using a unique `phone_or_email`, `full_name`, `password`, and optional `district` (defaults to `"Pakistan"`).
- **FR-AUTH-02:** Passwords shall be hashed using PBKDF2-HMAC-SHA256 with 100,000 iterations and a 16-byte random hex salt.
- **FR-AUTH-03:** Users shall be able to log in (`POST /api/auth/login`) and receive a `bearer` JWT (`HS256`, 30-day expiration).
- **FR-AUTH-04:** Authenticated users shall be able to retrieve their profile (`GET /api/auth/me`).
- **FR-AUTH-05:** Inactive accounts (`is_active == False`) shall be denied login with HTTP `403 Forbidden`.

### 3.2 Multimodal AI Crop Leaf Diagnosis (`routes_diagnose.py`, `image_service.py`)
- **FR-DIAG-01:** The system shall accept multipart form uploads (`POST /api/diagnose`) containing `file` (required), `crop` (optional), `symptoms` (optional), and `language` (`en`, `ur`, or `sd`, default `en`).
- **FR-DIAG-02:** The system shall enforce freemium monthly quotas for authenticated non-Pro users (`scans_used_this_month < monthly_scan_limit`, default `3`). Exceeding the limit shall return HTTP `402 Payment Required`.
- **FR-DIAG-03:** Uploaded files shall be validated for size (`100 bytes` to `8 MB`), format (`JPEG`, `PNG`, `WEBP`), structural integrity (`PIL.Image.verify()`), and minimum dimensions (`50x50`).
- **FR-DIAG-04:** Validated images shall be converted to RGB, resized to max `1600x1600` JPEG for Gemini Vision inference, and compressed to a `400x400` base64 JPEG thumbnail for storage.
- **FR-DIAG-05:** The AI service shall return structured diagnostic output including `crop`, `plant_status` (`healthy`, `possibly_diseased`, `unclear`), `diagnosis` (`name`, `confidence`, `reasoning_summary`), `symptoms`, `possible_causes`, `recommended_actions`, `prevention`, `urgency`, and `language`.
- **FR-DIAG-06:** Completed diagnoses shall be persisted to the `scans` table and increment `scans_used_this_month` for authenticated users.

### 3.3 Scan History Management (`routes_scans.py`)
- **FR-SCAN-01:** Users shall be able to list saved scans (`GET /api/scans`) with optional filters for `crop`, `plant_status`, `search` (matching crop, diagnosis name, or summary), `limit` (1–100, default 50), and `offset`.
- **FR-SCAN-02:** Authenticated users shall only view scans associated with their `user_id`; unauthenticated guests shall view guest scans (`user_id IS NULL`).
- **FR-SCAN-03:** Users shall be able to retrieve full details of a specific scan (`GET /api/scans/{scan_id}`) and delete a scan (`DELETE /api/scans/{scan_id}`).

### 3.4 Conversational AI Farming Assistant (`routes_chat.py`)
- **FR-CHAT-01:** The system shall provide a conversational endpoint (`POST /api/chat`) accepting `message`, `history`, `crop_context`, and `language` (`en`, `ur`, `sd`) to answer Pakistani agronomy, IPM, fertilizer, and weather questions.
- **FR-CHAT-02:** The system shall expose a chat readiness check (`GET /api/chat/health`) reporting whether the Gemini client is initialized.

### 3.5 Smart Weather-Aware Irrigation Advisor (`routes_irrigation.py`, `weather_service.py`)
- **FR-IRR-01:** The system shall compute irrigation recommendations (`POST /api/irrigation/advice`) given `crop`, `location` (or explicit `latitude`/`longitude`), `soil_type` (default `"Loam"`), and `growth_stage` (default `"Vegetative"`).
- **FR-IRR-02:** Location names shall resolve to coordinates for 11 supported Pakistani agricultural hubs (`Hyderabad`, `Sukkur`, `Larkana`, `Mirpur Khas`, `Nawabshah`, `Multan`, `Bahawalpur`, `Faisalabad`, `Sahiwal`, `Peshawar`, `Quetta`), falling back to Hyderabad, Sindh (`25.3960, 68.3578`) if unrecognized.
- **FR-IRR-03:** Live weather (`temperature_2m`, `relative_humidity_2m`, `precipitation`, `wind_speed_10m`, and `soil_moisture_0_to_1cm`) shall be fetched asynchronously from Open-Meteo.
- **FR-IRR-04:** Irrigation urgency shall adapt to live conditions:
  - `hold` when `precipitation > 5.0 mm`
  - `high` when `temperature > 36.0°C` and `humidity < 30.0%`
  - `low` when `temperature < 18.0°C`
  - `normal` otherwise.

### 3.6 Dosage Calculator & Dealer Lead Generation (`routes_dosage.py`, `dealer_service.py`)
- **FR-DOS-01:** The system shall calculate chemical dosage (`POST /api/dosage/calculate`) accepting `crop`, `disease_or_problem`, `land_size`, and `land_unit` (`acres` or `kanals`, where `1 acre = 8 kanals`).
- **FR-DOS-02:** Outputs shall include `chemical_active`, `product_trade_name`, `recommended_partner`, `required_quantity_liters`, `water_volume_liters`, `sprayer_tanks_20l` (ceiling of `water_volume / 20`), `estimated_spray_cost_pkr`, and application `instructions` for Wheat, Cotton, Rice, and a broad-spectrum default.
- **FR-DOS-03:** Users shall be able to query verified regional agri-dealers (`GET /api/dosage/dealers?district=...`).
- **FR-DOS-04:** Connecting with a dealer (`POST /api/dosage/leads`) shall record a `DealerLeadRecord` (with `estimated_commission_pkr = 100.0`) and return a pre-filled `https://wa.me/...` WhatsApp URL and dealer phone number.

### 3.7 Subscriptions & Payments (`routes_payments.py`)
- **FR-PAY-01:** The system shall expose available plans (`GET /api/payments/plans`):
  - `free`: Kisan Free (`PKR 0`, `3 Scans / Month`)
  - `pro_monthly`: Kisan Pro Monthly (`PKR 499`, `1 Month (30 Days)`, `Unlimited Scans`)
  - `kisan_season_pass`: Kisan Season Harvest Pass (`PKR 1,999`, `6 Months`, `Unlimited Scans`)
- **FR-PAY-02:** Authenticated users shall be able to subscribe (`POST /api/payments/subscribe`) via `easypaisa`, `jazzcash`, `sadapay`, or `card`, generating a unique transaction reference (`EP-...`, `JC-...`, `SP-...`, `CARD-...`), persisting a `PaymentRecord`, and upgrading `subscription_tier`, `monthly_scan_limit` (`99999`), and `subscription_expires_at`.
- **FR-PAY-03:** Authenticated users shall be able to view their payment history (`GET /api/payments/history`).

### 3.8 Enterprise Agri-Lending & Insurance (`routes_enterprise.py`)
- **FR-ENT-01:** Enterprise partners shall be able to generate a Crop Health & Risk Assessment Certificate (`POST /api/enterprise/crop-health-assessment`) mapping `severity` (`low`, `moderate`, `high`, `critical`) to `field_risk_index_pct`, `crop_health_grade` (`A`–`D`), `loan_eligibility_recommendation`, and a 16-character uppercase SHA-256 `verification_hash`.

### 3.9 WhatsApp Bot & Telco Micro-Billing (`routes_whatsapp.py`)
- **FR-WA-01:** The system shall support Meta WhatsApp Cloud API webhook verification (`GET /api/whatsapp/webhook` with verify token `cropsathi_bot_token_2026`).
- **FR-WA-02:** Incoming WhatsApp events (`POST /api/whatsapp/webhook`) shall log a telco direct operator billing event (`PKR 10.0` per scan for Jazz/Telenor/Zong).
- **FR-WA-03:** The system shall expose bot connection metadata (`GET /api/whatsapp/bot-info`).

### 3.10 System Health & Diagnostics (`routes_health.py`)
- **FR-SYS-01:** `GET /api/health` shall verify database connectivity (`SELECT 1`) and return `online` or `degraded`.
- **FR-SYS-02:** `GET /api/health/ai` shall report Gemini configuration status without exposing the API key.

---

## 4. External Interface Requirements

### 4.1 User Interface (Frontend Routes)
The frontend (`frontend/src/App.tsx`) implements a 2-page core architecture with backward-compatible route aliases:
- `/` — `Landing` page (product overview, value proposition, entry CTAs)
- `/app?tab={diagnose|assistant|irrigation|history}` — `Workspace` studio combining:
  - **AI Leaf Doctor (`diagnose`):** Drag-and-drop/camera image upload, language selector, diagnosis result card, dosage calculator card.
  - **Farming Assistant (`assistant`):** Multilingual chat interface with context handoff from diagnosis results.
  - **Smart Irrigation (`irrigation`):** District/crop/soil/growth-stage selector with live Open-Meteo telemetry.
  - **Scan History (`history`):** Searchable, filterable list of past scans with detail modal and deletion.
- `/diagnose`, `/assistant`, `/irrigation`, `/history` — Redirects preserving `location.state` to `/app?tab=...`
- `/about` — `AboutPage` (photo guidelines, supported crops, agricultural disclaimers)
- Modals & Banners: `AuthModal`, `PricingModal`, `AiStatusBanner`, `InstallPwaBanner`

### 4.2 REST API Endpoints Summary
Base URL prefix: `/api`
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Root service metadata |
| `GET` | `/api/health` | Public | System & DB health check |
| `GET` | `/api/health/ai` | Public | Gemini AI configuration check |
| `POST` | `/api/auth/register` | Public | Register new user |
| `POST` | `/api/auth/login` | Public | Authenticate & issue JWT |
| `GET` | `/api/auth/me` | Bearer | Current user profile |
| `POST` | `/api/diagnose` | Optional | Upload & diagnose crop leaf |
| `GET` | `/api/scans` | Optional | List/filter scan history |
| `GET` | `/api/scans/{scan_id}` | Public | Get scan details |
| `DELETE` | `/api/scans/{scan_id}` | Public | Delete scan record |
| `POST` | `/api/chat` | Public | Conversational agronomy chat |
| `GET` | `/api/chat/health` | Public | Chat readiness status |
| `POST` | `/api/irrigation/advice` | Public | Weather-aware irrigation advice |
| `POST` | `/api/dosage/calculate` | Public | Spray dosage & cost calculator |
| `GET` | `/api/dosage/dealers` | Public | List verified agri-dealers |
| `POST` | `/api/dosage/leads` | Optional | Record dealer lead & WhatsApp link |
| `POST` | `/api/payments/subscribe` | Bearer | Subscribe to Pro / Season Pass |
| `GET` | `/api/payments/plans` | Public | List subscription plans |
| `GET` | `/api/payments/history` | Bearer | User payment history |
| `POST` | `/api/enterprise/crop-health-assessment` | Public | Generate lending/insurance certificate |
| `GET/POST` | `/api/whatsapp/webhook` | Public | Meta WhatsApp Cloud API webhook |
| `GET` | `/api/whatsapp/bot-info` | Public | Official WhatsApp bot link & info |

---

## 5. Data Requirements & Database Schema

### 5.1 Entity-Relationship Overview
1. **`users` (`User`)**
   - `id` (String(36), PK, UUID), `phone_or_email` (String(100), Unique, Indexed), `full_name` (String(100)), `district` (String(100)), `hashed_password` (String(255)), `salt` (String(64)), `is_active` (Boolean), `subscription_tier` (String(50)), `scans_used_this_month` (Integer), `monthly_scan_limit` (Integer), `subscription_expires_at` (DateTime), `created_at` (DateTime).
2. **`scans` (`ScanRecord`)**
   - `id` (String(36), PK, UUID), `user_id` (String(36), Indexed, Nullable), `crop_type` (String(100), Indexed), `plant_status` (String(50)), `diagnosis_name` (String(255), Indexed), `confidence` (Float), `analysis_summary` (Text), `symptoms` (JSON), `possible_causes` (JSON), `recommended_actions` (JSON), `prevention` (JSON), `urgency` (String(50)), `language` (String(10)), `image_data` (Text, Base64 thumbnail), `created_at` (DateTime, Indexed).
3. **`payments` (`PaymentRecord`)**
   - `id` (String(36), PK, UUID), `user_id` (String(36), Indexed), `plan_id` (String(50)), `amount_pkr` (Float), `payment_gateway` (String(50)), `account_number` (String(50)), `transaction_reference` (String(100), Unique, Indexed), `status` (String(20)), `created_at` (DateTime).
4. **`dealer_leads` (`DealerLeadRecord`)**
   - `id` (String(36), PK, UUID), `user_id` (String(36), Indexed, Nullable), `dealer_id` (String(50), Indexed), `dealer_name` (String(200)), `district` (String(100)), `crop` (String(100)), `chemical_prescribed` (String(200)), `estimated_commission_pkr` (Float), `status` (String(30)), `created_at` (DateTime).

---

## 6. Non-Functional Requirements

### 6.1 Security
- Passwords hashed with PBKDF2-HMAC-SHA256 (100,000 iterations) and per-user random salt.
- Stateless JWT authentication (`HS256`, 30-day token validity).
- Secrets (`GEMINI_API_KEY`, `DATABASE_URL`, `JWT_SECRET_KEY`) loaded via environment variables; never exposed in health or error responses.
- Generic unhandled exception handler returning HTTP `500` without leaking stack traces to clients.

### 6.2 Reliability & Availability
- Graceful fallback in weather service: if Open-Meteo fails or times out (`6.0s` timeout), `calculate_irrigation_advice` falls back to baseline meteorological defaults (`30.0°C`, `0.0 mm` precipitation, `40.0%` RH).
- Database write failures during `/api/diagnose` are logged and rolled back without discarding the AI diagnosis response returned to the farmer.

### 6.3 Performance & Bandwidth Optimization
- Uploaded images are compressed and resized to max `1600x1600` (quality 88) for AI inference and `400x400` (quality 75) for database/UI thumbnails, minimizing mobile data usage in rural Pakistani networks.

### 6.4 Localization & Accessibility
- Full support for English (`en`), Urdu (`ur`), and Sindhi (`sd`) across diagnosis outputs, chat assistant, and UI labels.
- Mobile-first responsive layout, PWA installability, and native Android APK support.

---

## 7. Technology Stack Summary

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18.3.1, TypeScript 5.6.3, Vite 5.4.10, Tailwind CSS 3.4.14, React Router 6.28.0, Axios 1.7.7, Lucide React 0.460.0 |
| **Mobile / PWA** | Capacitor 8.6.0 (`@capacitor/core`, `@capacitor/android`), Service Worker (`sw.js`), Web App Manifest |
| **Backend** | FastAPI >=0.115.0, Uvicorn >=0.30.0, Pydantic >=2.8.0, SQLAlchemy >=2.0.30, Pillow >=10.4.0, HTTPX >=0.27.0, PyJWT >=2.8.0 |
| **AI & External APIs** | Google Gemini API (`google-genai >=1.0.0`), Open-Meteo API, Meta WhatsApp Cloud API |
| **Database** | PostgreSQL (`psycopg2-binary >=2.9.9`) / SQLite |
| **Testing & DevOps** | Pytest >=8.0.0 (`backend/tests/`), Docker & Docker Compose, Vercel, Render, Firebase |
