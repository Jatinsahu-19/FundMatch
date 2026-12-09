"""
FundWise AI — Proposals Routes
Phase 3: Placeholder router. Full implementation in Phase 6.
"""
from fastapi import APIRouter

router = APIRouter()


@router.post("/generate")
def generate_proposal():
    """Generate a proposal draft using Granite. Full implementation in Phase 6."""
    return {"message": "Proposal generation — coming in Phase 6"}


@router.get("")
def list_proposals():
    """List all proposal drafts. Full implementation in Phase 6."""
    return {"message": "Proposals list — coming in Phase 6", "proposals": []}


@router.get("/{proposal_id}")
def get_proposal(proposal_id: str):
    """Get a single proposal draft. Full implementation in Phase 6."""
    return {"message": f"Proposal {proposal_id} — coming in Phase 6"}


@router.put("/{proposal_id}")
def update_proposal(proposal_id: str):
    """Update a proposal draft. Full implementation in Phase 6."""
    return {"message": f"Update proposal {proposal_id} — coming in Phase 6"}
