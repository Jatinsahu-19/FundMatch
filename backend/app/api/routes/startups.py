"""
FundWise AI — Startup Profile Routes
Handles creating, reading, and updating a user's startup profile.

Endpoints:
  POST /api/v1/startups/profile  — Create profile
  GET  /api/v1/startups/profile  — Get own profile
  PUT  /api/v1/startups/profile  — Update profile
"""
import uuid
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status, Depends

from app.models.startup import StartupProfileCreate, StartupProfileResponse
from app.core.config import settings
from app.services import cloudant_service
from app.api.dependencies import get_current_user

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/profile", response_model=StartupProfileResponse, status_code=status.HTTP_201_CREATED)
def create_profile(
    body: StartupProfileCreate,
    current_user: dict = Depends(get_current_user),
):
    """
    Create the authenticated user's startup profile.
    Only one profile per user is allowed.
    """
    user_id = current_user["_id"]

    # Check if profile already exists for this user
    existing = cloudant_service.query_by_field(
        settings.cloudant_db_startups, "user_id", user_id
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A startup profile already exists. Use PUT to update it.",
        )

    profile_id = f"sp_{uuid.uuid4().hex}"
    now = datetime.now(timezone.utc).isoformat()

    profile_doc = {
        **body.model_dump(),
        "type": "startup_profile",
        "user_id": user_id,
        "created_at": now,
        "updated_at": now,
    }

    # Serialize nested location object
    if hasattr(profile_doc.get("location"), "model_dump"):
        profile_doc["location"] = profile_doc["location"].model_dump()

    created = cloudant_service.create_document(
        settings.cloudant_db_startups, profile_id, profile_doc
    )

    logger.info(f"Startup profile created: {profile_id} for user: {user_id}")

    return StartupProfileResponse(
        **{k: v for k, v in created.items() if k not in ("_rev", "type", "password_hash")},
        id=created["_id"],
        user_id=created["user_id"],
        created_at=created["created_at"],
        updated_at=created["updated_at"],
    )


@router.get("/profile", response_model=StartupProfileResponse)
def get_profile(current_user: dict = Depends(get_current_user)):
    """
    Return the authenticated user's startup profile.
    """
    user_id = current_user["_id"]
    profiles = cloudant_service.query_by_field(
        settings.cloudant_db_startups, "user_id", user_id
    )

    if not profiles:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No startup profile found. Create one with POST /startups/profile.",
        )

    profile = profiles[0]
    return StartupProfileResponse(
        **{k: v for k, v in profile.items() if k not in ("_rev", "type")},
        id=profile["_id"],
        user_id=profile["user_id"],
        created_at=profile["created_at"],
        updated_at=profile["updated_at"],
    )


@router.put("/profile", response_model=StartupProfileResponse)
def update_profile(
    body: StartupProfileCreate,
    current_user: dict = Depends(get_current_user),
):
    """
    Update the authenticated user's startup profile.
    Replaces all fields — partial update support will be added in a later phase.
    """
    user_id = current_user["_id"]
    profiles = cloudant_service.query_by_field(
        settings.cloudant_db_startups, "user_id", user_id
    )

    if not profiles:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No startup profile found. Create one with POST first.",
        )

    existing = profiles[0]
    now = datetime.now(timezone.utc).isoformat()

    updated_doc = {
        **body.model_dump(),
        "type": "startup_profile",
        "user_id": user_id,
        "_rev": existing["_rev"],   # Required by Cloudant for updates
        "created_at": existing["created_at"],
        "updated_at": now,
    }

    if hasattr(updated_doc.get("location"), "model_dump"):
        updated_doc["location"] = updated_doc["location"].model_dump()

    updated = cloudant_service.update_document(
        settings.cloudant_db_startups, existing["_id"], updated_doc
    )

    return StartupProfileResponse(
        **{k: v for k, v in updated.items() if k not in ("_rev", "type")},
        id=updated["_id"],
        user_id=updated["user_id"],
        created_at=updated["created_at"],
        updated_at=updated["updated_at"],
    )
