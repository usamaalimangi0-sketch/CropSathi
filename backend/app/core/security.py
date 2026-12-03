import os
import secrets
import hashlib
import jwt
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import Header, HTTPException, status, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.core.config import settings
from app.core.logging import logger

# Secret key for JWT signing: require JWT_SECRET_KEY in environment; generate ephemeral dev secret if unset
_env_jwt_secret = os.getenv("JWT_SECRET_KEY", "").strip()
if not _env_jwt_secret:
    if settings.ENVIRONMENT == "production":
        raise RuntimeError("JWT_SECRET_KEY environment variable must be set in production.")
    _env_jwt_secret = secrets.token_hex(32)
    logger.warning("JWT_SECRET_KEY not set in environment; using ephemeral development key.")

JWT_SECRET_KEY = _env_jwt_secret
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = 30

def hash_password(password: str, salt: Optional[str] = None) -> tuple[str, str]:
    """Securely hash a password using PBKDF2 with SHA-256 and unique salt."""
    if not salt:
        salt = os.urandom(16).hex()
    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100000
    ).hex()
    return hashed, salt

def verify_password(plain_password: str, hashed_password: str, salt: str) -> bool:
    """Verify that a plain text password matches the stored hash."""
    hashed, _ = hash_password(plain_password, salt)
    return hashed == hashed_password

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Generate a signed JWT token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[dict]:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except Exception:
        return None

def extract_bearer_token(authorization: Optional[str]) -> Optional[str]:
    """Helper to extract token from Authorization: Bearer <token>."""
    if not authorization:
        return None
    parts = authorization.split()
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1]
    return authorization

def get_current_user_optional(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """Returns the authenticated user if valid token is provided, otherwise None."""
    token = extract_bearer_token(authorization)
    if not token:
        return None

    payload = decode_access_token(token)
    if not payload:
        return None

    user_id = payload.get("sub")
    if not user_id:
        return None

    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    return user

def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> User:
    """Strict dependency requiring authenticated user; raises 401 otherwise."""
    user = get_current_user_optional(authorization=authorization, db=db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in to access this feature.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_expert_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Allow only authorized agricultural experts (agronomist or admin)."""
    if (current_user.role or "farmer").lower() not in ("agronomist", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Expert authorization required. Only verified agronomists or administrators may approve agricultural records.",
        )
    return current_user
