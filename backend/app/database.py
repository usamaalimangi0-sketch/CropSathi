from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings
from app.core.logging import logger

# Normalize database URL for PostgreSQL (SQLAlchemy 2.0 with psycopg2 requires postgresql+psycopg2://)
raw_db_url = settings.DATABASE_URL
if raw_db_url.startswith("postgres://"):
    raw_db_url = raw_db_url.replace("postgres://", "postgresql+psycopg2://", 1)
elif raw_db_url.startswith("postgresql://") and not raw_db_url.startswith("postgresql+"):
    raw_db_url = raw_db_url.replace("postgresql://", "postgresql+psycopg2://", 1)

# SQLite specific connect args
connect_args = {"check_same_thread": False} if "sqlite" in raw_db_url else {}

engine = create_engine(
    raw_db_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    logger.info("Initializing database tables...")
    # Import all models before create_all
    import app.models.user  # noqa: F401
    import app.models.scan  # noqa: F401
    import app.models.payment  # noqa: F401
    import app.models.lead  # noqa: F401
    import app.models.knowledge  # noqa: F401
    import app.models.ecosystem  # noqa: F401
    Base.metadata.create_all(bind=engine)

    # Safe auto-migration for SQLite and PostgreSQL to add new columns if tables already existed
    scan_new_columns = [
        ("user_id", "VARCHAR(36)"),
        ("alternative_causes", "JSON"),
        ("confidence_level", "VARCHAR(30) DEFAULT 'moderate'"),
        ("decision_outcome", "VARCHAR(40) DEFAULT 'AI Guidance'"),
        ("expert_review_needed", "BOOLEAN DEFAULT FALSE"),
        ("expert_review_status", "VARCHAR(30) DEFAULT 'not_required'"),
        ("additional_info_needed", "JSON"),
        ("context_metadata", "JSON"),
        ("farmer_feedback", "VARCHAR(30)"),
        ("farmer_feedback_note", "TEXT"),
        ("feedback_submitted_at", "TIMESTAMP"),
        ("knowledge_verified", "BOOLEAN DEFAULT FALSE"),
        ("knowledge_status", "VARCHAR(40) DEFAULT 'ai_generated_unverified'"),
        ("verified_references", "JSON"),
    ]

    if "sqlite" in str(engine.url):
        try:
            from sqlalchemy import text
            with engine.begin() as conn:
                # 1. Check scans table
                res_scans = conn.execute(text("PRAGMA table_info(scans)")).fetchall()
                scan_cols = [row[1] for row in res_scans]
                if scan_cols:
                    for col_name, col_type in scan_new_columns:
                        if col_name not in scan_cols:
                            sql_type = "DATETIME" if col_type == "TIMESTAMP" else col_type
                            conn.execute(text(f"ALTER TABLE scans ADD COLUMN {col_name} {sql_type}"))
                            logger.info(f"Auto-migrated scans table: added {col_name} column.")

                # 2. Check users table for monetization & profile fields
                res_users = conn.execute(text("PRAGMA table_info(users)")).fetchall()
                user_cols = [row[1] for row in res_users]
                user_new_cols = [
                    ("subscription_tier", "VARCHAR(50) DEFAULT 'free'"),
                    ("scans_used_this_month", "INTEGER DEFAULT 0"),
                    ("monthly_scan_limit", "INTEGER DEFAULT 3"),
                    ("subscription_expires_at", "DATETIME"),
                    ("role", "VARCHAR(30) DEFAULT 'farmer'"),
                    ("village", "VARCHAR(120)"),
                    ("farm_size_acres", "FLOAT"),
                    ("preferred_language", "VARCHAR(10) DEFAULT 'en'"),
                    ("location_consent", "BOOLEAN DEFAULT FALSE"),
                    ("farm_latitude", "FLOAT"),
                    ("farm_longitude", "FLOAT"),
                    ("notification_consent", "BOOLEAN DEFAULT TRUE"),
                    ("is_verified_expert", "BOOLEAN DEFAULT FALSE"),
                ]
                if user_cols:
                    for col_name, col_type in user_new_cols:
                        if col_name not in user_cols:
                            conn.execute(text(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}"))
                    logger.info("Auto-migrated users table: verified profile & monetization columns.")
        except Exception as e:
            logger.warning(f"SQLite migration check notice: {e}")
    else:
        try:
            from sqlalchemy import text
            with engine.begin() as conn:
                for col_name, col_type in scan_new_columns:
                    conn.execute(text(f"ALTER TABLE scans ADD COLUMN IF NOT EXISTS {col_name} {col_type}"))
                pg_user_cols = [
                    ("role", "VARCHAR(30) DEFAULT 'farmer'"),
                    ("village", "VARCHAR(120)"),
                    ("farm_size_acres", "FLOAT"),
                    ("preferred_language", "VARCHAR(10) DEFAULT 'en'"),
                    ("location_consent", "BOOLEAN DEFAULT FALSE"),
                    ("farm_latitude", "FLOAT"),
                    ("farm_longitude", "FLOAT"),
                    ("notification_consent", "BOOLEAN DEFAULT TRUE"),
                    ("is_verified_expert", "BOOLEAN DEFAULT FALSE"),
                ]
                for col_name, col_type in pg_user_cols:
                    conn.execute(text(f"ALTER TABLE users ADD COLUMN IF NOT EXISTS {col_name} {col_type}"))
            logger.info("PostgreSQL scans & users table schema verified.")
        except Exception as e:
            logger.warning(f"PostgreSQL migration check notice: {e}")

    logger.info("Database tables initialized successfully.")

# Ensure tables are created upon initialization
init_db()
