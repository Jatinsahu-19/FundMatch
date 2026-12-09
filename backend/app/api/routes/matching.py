"""
FundWise AI — Matching Routes
Phase 3: Placeholder router. Full implementation in Phase 6.
"""
from fastapi import APIRouter

router = APIRouter()


@router.post("/run")
def run_matching():
    """Run the matching pipeline. Full implementation in Phase 6."""
    return {"message": "Matching endpoint — coming in Phase 6"}


@router.get("/results")
def get_results():
    """Get cached matching results. Full implementation in Phase 6."""
    return {"message": "Results endpoint — coming in Phase 6", "matched": []}


@router.get("/compare")
def compare_opportunities(ids: str = ""):
    """Compare opportunities side by side. Full implementation in Phase 6."""
    return {"message": "Compare endpoint — coming in Phase 6"}
