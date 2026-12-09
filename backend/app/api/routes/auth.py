"""
FundWise AI — Authentication Routes
Handles user registration and login.

Endpoints:
  POST /api/v1/auth/register  — Create a new account
  POST /api/v1/auth/login     — Login and get JWT token
  GET  /api/v1/auth/me        — Get current user (requires token)
"""
import uuid
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, EmailStr, Field

from app.core.security import hash_password, verify_password, create_access_token
from app.core.config import settings
from app.services import cloudant_service
from app.api.dependencies import get_current_user

router = APIRouter()
logger = logging.getLogger(__name__)


# ── Request / Response Models ─────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    is_active: bool
    created_at: str


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest):
    """
    Create a new user account.
    - Email must be unique.
    - Password is stored as a bcrypt hash — the plain-text password is never saved.
    """
    # Check if email already exists
    existing = cloudant_service.query_by_field(
        settings.cloudant_db_users, "email", body.email.lower()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    # Build the user document
    user_id = f"usr_{uuid.uuid4().hex}"
    now = datetime.now(timezone.utc).isoformat()
    user_doc = {
        "type": "user",
        "name": body.name.strip(),
        "email": body.email.lower(),
        "password_hash": hash_password(body.password),
        "is_active": True,
        "created_at": now,
    }

    # Save to Cloudant
    created = cloudant_service.create_document(
        settings.cloudant_db_users, user_id, user_doc
    )

    logger.info(f"New user registered: {user_id}")

    return UserResponse(
        id=created["_id"],
        name=created["name"],
        email=created["email"],
        is_active=created["is_active"],
        created_at=created["created_at"],
    )


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest):
    """
    Login with email and password.
    Returns a JWT access token valid for the duration set in settings.
    """
    # Find user by email
    users = cloudant_service.query_by_field(
        settings.cloudant_db_users, "email", body.email.lower()
    )

    if not users:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    user = users[0]

    # Verify password
    if not verify_password(body.password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    # Create JWT token
    token = create_access_token(data={"sub": user["_id"]})

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.jwt_expiry_minutes * 60,
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: dict = Depends(get_current_user)):
    """
    Return the currently authenticated user's details.
    Requires a valid Bearer token in the Authorization header.
    """
    return UserResponse(
        id=current_user["_id"],
        name=current_user["name"],
        email=current_user["email"],
        is_active=current_user["is_active"],
        created_at=current_user["created_at"],
    )
