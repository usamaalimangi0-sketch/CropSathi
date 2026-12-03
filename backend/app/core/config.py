import os
from typing import List
from dotenv import load_dotenv

# Load .env file from backend directory or parent
load_dotenv()


class Settings:
    PROJECT_NAME: str = "CropSathi AI"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development").strip().lower()

    # Gemini AI (loaded strictly from environment)
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest").strip()

    # Database: read from DATABASE_URL env var; safe local SQLite fallback if unset
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./cropsathi.db").strip()

    # WhatsApp Cloud API verification token
    WHATSAPP_VERIFY_TOKEN: str = os.getenv("WHATSAPP_VERIFY_TOKEN", "").strip()

    # CORS: explicit origins only (never wildcard '*' with allow_credentials=True)
    FRONTEND_ORIGIN: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").strip()
    ALLOWED_ORIGINS: List[str] = [
        origin.strip()
        for origin in os.getenv(
            "ALLOWED_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://localhost:8000",
        ).split(",")
        if origin.strip() and origin.strip() != "*"
    ]
    if FRONTEND_ORIGIN and FRONTEND_ORIGIN not in ALLOWED_ORIGINS and FRONTEND_ORIGIN != "*":
        ALLOWED_ORIGINS.append(FRONTEND_ORIGIN)

    # File uploads
    MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "8"))
    MAX_UPLOAD_SIZE_BYTES: int = MAX_UPLOAD_SIZE_MB * 1024 * 1024

    # Rate limiting (requests per window)
    RATE_LIMIT_WINDOW_SECONDS: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
    RATE_LIMIT_AUTH_MAX: int = int(os.getenv("RATE_LIMIT_AUTH_MAX", "30"))
    RATE_LIMIT_DIAGNOSE_MAX: int = int(os.getenv("RATE_LIMIT_DIAGNOSE_MAX", "20"))

    # Server
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))

    @classmethod
    def is_gemini_configured(cls) -> bool:
        return bool(
            cls.GEMINI_API_KEY
            and len(cls.GEMINI_API_KEY) > 10
            and not cls.GEMINI_API_KEY.startswith("replace_")
        )


settings = Settings()
