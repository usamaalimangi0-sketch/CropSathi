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
    Base.metadata.create_all(bind=engine)

    # Safe auto-migration for SQLite to add new monetization columns if tables already existed
    if "sqlite" in str(engine.url):
        try:
            from sqlalchemy import text
            with engine.begin() as conn:
                # 1. Check scans table
                res_scans = conn.execute(text("PRAGMA table_info(scans)")).fetchall()
                scan_cols = [row[1] for row in res_scans]
                if scan_cols and "user_id" not in scan_cols:
                    conn.execute(text("ALTER TABLE scans ADD COLUMN user_id VARCHAR(36)"))
                    logger.info("Auto-migrated scans table: added user_id column.")

                # 2. Check users table for monetization fields
                res_users = conn.execute(text("PRAGMA table_info(users)")).fetchall()
                user_cols = [row[1] for row in res_users]
                if user_cols:
                    if "subscription_tier" not in user_cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN subscription_tier VARCHAR(50) DEFAULT 'free'"))
                    if "scans_used_this_month" not in user_cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN scans_used_this_month INTEGER DEFAULT 0"))
                    if "monthly_scan_limit" not in user_cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN monthly_scan_limit INTEGER DEFAULT 3"))
                    if "subscription_expires_at" not in user_cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN subscription_expires_at DATETIME"))
                    logger.info("Auto-migrated users table: verified monetization columns.")
        except Exception as e:
            logger.warning(f"SQLite migration check notice: {e}")

    logger.info("Database tables initialized successfully.")

# Ensure tables are created upon initialization
init_db()
