"""
FundWise AI — Matching Result Pydantic Models
Phase 1: Model definitions (no business logic yet).
"""
from datetime import datetime
from typing import List
from enum import Enum
from pydantic import BaseModel, Field
import uuid


class EligibilityStatusEnum(str, Enum):
    eligible = "eligible"
    possibly_eligible = "possibly_eligible"
    not_eligible = "not_eligible"
    insufficient_info = "insufficient_info"


class MatchScores(BaseModel):
    domain_match: float = Field(ge=0.0, le=1.0)
    stage_match: float = Field(ge=0.0, le=1.0)
    eligibility_match: float = Field(ge=0.0, le=1.0)
    location_match: float = Field(ge=0.0, le=1.0)
    funding_range_match: float = Field(ge=0.0, le=1.0)
    overall_score: float = Field(ge=0.0, le=1.0)


class MatchingResult(BaseModel):
    """Computed by OpportunityMatchingAgent and stored in Cloudant."""
    id: str = Field(default_factory=lambda: f"match_{uuid.uuid4().hex}")
    user_id: str
    startup_id: str
    opportunity_id: str
    scores: MatchScores
    eligibility_status: EligibilityStatusEnum
    mandatory_failed: List[str] = []     # list of failed mandatory conditions
    explanation: str                     # plain English explanation for the user
    computed_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True


class MatchingResultResponse(MatchingResult):
    """Same as MatchingResult — no extra fields needed for API response."""
    pass
