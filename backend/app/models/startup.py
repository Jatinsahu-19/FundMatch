"""
FundWise AI — Startup Profile Pydantic Models
Phase 1: Model definitions (no business logic yet).
"""
from datetime import datetime
from typing import Optional
from enum import Enum
from pydantic import BaseModel, Field
import uuid


class DomainEnum(str, Enum):
    agritech = "agritech"
    edtech = "edtech"
    healthtech = "healthtech"
    fintech = "fintech"
    cleantech = "cleantech"
    manufacturing = "manufacturing"
    other = "other"


class StageEnum(str, Enum):
    idea = "idea"
    validation = "validation"
    early_stage = "early_stage"
    growth = "growth"
    scale = "scale"


class IncorporationStatusEnum(str, Enum):
    not_incorporated = "not_incorporated"
    registered = "registered"
    dpiit_recognized = "dpiit_recognized"


class Location(BaseModel):
    city: str
    state: str
    country: str = "India"


class StartupProfileCreate(BaseModel):
    """Used when a user submits their startup profile."""
    startup_name: str = Field(min_length=2, max_length=200)
    domain: DomainEnum
    stage: StageEnum
    location: Location
    funding_requirement_inr: int = Field(gt=0)
    business_description: str = Field(min_length=50, max_length=2000)
    team_size: int = Field(gt=0)
    incorporation_status: IncorporationStatusEnum
    dpiit_number: Optional[str] = None


class StartupProfileInDB(StartupProfileCreate):
    """Full model stored in Cloudant."""
    id: str = Field(default_factory=lambda: f"sp_{uuid.uuid4().hex}")
    user_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True


class StartupProfileResponse(StartupProfileCreate):
    """Returned to the frontend."""
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime
