"""
FundWise AI — API Dependencies
FastAPI dependency functions injected into route handlers.
The get_current_user dependency protects authenticated endpoints.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import decode_access_token
from app.core.config import settings
from app.services import cloudant_service

# Bearer token scheme — reads the Authorization: Bearer <token> header
bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    """
    FastAPI dependency that validates the JWT token and returns the current user.

    Usage in a route:
        @router.get("/protected")
        def protected_route(user: dict = Depends(get_current_user)):
            return {"user_id": user["_id"]}

    Raises:
        401 if token is missing, invalid, or expired.
        401 if the user no longer exists in the database.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    user_id = decode_access_token(credentials.credentials)
    if not user_id:
        raise credentials_exception

    user = cloudant_service.get_document(settings.cloudant_db_users, user_id)
    if not user:
        raise credentials_exception

    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    return user
