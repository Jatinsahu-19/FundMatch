"""
FundWise AI — Funding Opportunity Pydantic Models
Phase 1: Model definitions (no business logic yet).
"""
from datetime import date, datetime
from typing import List, Optional
from enum import Enum
from pydantic import BaseModel, Field, HttpUrl


class FundingTypeEnum(str, Enum):
    grant = "grant"
    equity = "equity"
    loan = "loan"
    prize = "prize"
    incubation = "incubation"


class OpportunityBase(BaseModel):
    title: str
    organization: str
    ministry: str
    funding_amount_min_inr: Optional[int] = None
    funding_amount_max_inr: Optional[int] = None
    funding_type: FundingTypeEnum
    eligible_domains: List[str]      # domain enum values or ["all"]
    eligible_stages: List[str]       # stage enum values or ["all"]
    eligible_locations: List[str]    # state names or ["all_india"]
    eligibility_criteria: List[str]
    mandatory_conditions: List[str]  # failing any of these → not_eligible
    required_documents: List[str]
    deadline: Optional[date] = None
    is_rolling: bool = False         # True = no fixed deadline
    application_url: str
    official_source_url: str
    last_verified: date
    verified_by: str
    is_active: bool = True
    tags: List[str] = []


class OpportunityInDB(OpportunityBase):
    """Full model stored in Cloudant."""
    id: str                          # e.g. "opp_startup-india-seed-fund"
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True


class OpportunityResponse(OpportunityBase):
    """Returned to the frontend."""
    id: str
    created_at: datetime
