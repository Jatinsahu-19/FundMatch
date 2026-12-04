"""
FundWise AI — User Pydantic Models
Phase 1: Model definitions (no business logic yet).
"""
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field
import uuid


class UserBase(BaseModel):
    name: str
    email: EmailStr


class UserCreate(UserBase):
    """Used for registration — accepts plain-text password."""
    password: str = Field(min_length=8)


class UserInDB(UserBase):
    """Internal model — includes hashed password, never sent to client."""
    id: str = Field(default_factory=lambda: f"usr_{uuid.uuid4().hex}")
    password_hash: str
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        # Allow populating from Cloudant document fields
        populate_by_name = True


class UserResponse(UserBase):
    """Safe user model returned by the API — no password fields."""
    id: str
    is_active: bool
    created_at: datetime
