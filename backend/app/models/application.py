"""
FundWise AI — Application (Proposal Draft) Pydantic Models
Phase 1: Model definitions (no business logic yet).
"""
from datetime import datetime
from typing import Optional
from enum import Enum
from pydantic import BaseModel, Field
import uuid


class ApplicationStatusEnum(str, Enum):
    draft = "draft"
    reviewed = "reviewed"
    submitted = "submitted"
    rejected = "rejected"


class ProposalContent(BaseModel):
    """The five sections of an AI-generated proposal draft."""
    startup_summary: str = ""
    problem_statement: str = ""
    proposed_solution: str = ""
    project_description: str = ""
    funding_justification: str = ""


class GenerationMetadata(BaseModel):
    """Tracks how and when this draft was generated."""
    model_used: str = "ibm/granite-13b-instruct-v2"
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    human_reviewed: bool = False
    review_notes: Optional[str] = None


class ApplicationCreate(BaseModel):
    """Used when requesting a new proposal generation."""
    startup_id: str
    opportunity_id: str


class ApplicationInDB(BaseModel):
    """Full model stored in Cloudant."""
    id: str = Field(default_factory=lambda: f"app_{uuid.uuid4().hex}")
    user_id: str
    startup_id: str
    opportunity_id: str
    proposal_content: ProposalContent = Field(default_factory=ProposalContent)
    generation_metadata: GenerationMetadata = Field(default_factory=GenerationMetadata)
    status: ApplicationStatusEnum = ApplicationStatusEnum.draft
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True


class ApplicationResponse(ApplicationInDB):
    """Returned to the frontend — same as InDB for now."""
    pass
