"""
FundWise AI — Opportunities Routes
Phase 3: Placeholder router. Full implementation in Phase 4.
"""
from fastapi import APIRouter

router = APIRouter()


@router.get("")
def list_opportunities():
    """List all funding opportunities. Full implementation in Phase 4."""
    return {"message": "Opportunities endpoint — coming in Phase 4", "results": []}


@router.get("/deadlines")
def get_deadlines():
    """Get upcoming deadlines. Full implementation in Phase 4."""
    return {"message": "Deadlines endpoint — coming in Phase 4", "deadlines": []}


@router.get("/search")
def search_opportunities(q: str = ""):
    """Search opportunities by keyword. Full implementation in Phase 4."""
    return {"message": "Search endpoint — coming in Phase 4", "results": []}


@router.get("/{opportunity_id}")
def get_opportunity(opportunity_id: str):
    """Get a single opportunity. Full implementation in Phase 4."""
    return {"message": f"Opportunity {opportunity_id} — coming in Phase 4"}
