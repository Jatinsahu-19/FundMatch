"""
FundWise AI — Matching Routes
Runs the full agent pipeline and returns ranked, scored opportunities.

Endpoints:
  POST /api/v1/matching/run       — Run full matching pipeline
  GET  /api/v1/matching/results   — Get cached matching results
  GET  /api/v1/matching/compare   — Compare selected opportunities side by side
  GET  /api/v1/matching/deadlines — Deadline categorization
"""
import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status, Depends

from app.core.config import settings
from app.services import cloudant_service
from app.api.dependencies import get_current_user

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/run")
def run_matching(current_user: dict = Depends(get_current_user)):
    """
    Run the full matching pipeline for the authenticated user's startup profile.
    Calls all 5 agents via the AgentOrchestrator.

    Returns opportunities ranked by relevance score, with eligibility status
    and explanation for each.
    """
    from app.core.orchestrator import AgentOrchestrator

    try:
        orchestrator = AgentOrchestrator()
        result = orchestrator.run_matching(user_id=current_user["_id"])
        return result
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Matching pipeline failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Matching pipeline error: {str(e)[:200]}",
        )


@router.get("/results")
def get_cached_results(current_user: dict = Depends(get_current_user)):
    """
    Return the most recent cached matching results for the current user.
    Run POST /matching/run first to generate results.
    """
    cloudant_service.ensure_database_exists(settings.cloudant_db_matching)
    results = cloudant_service.query_by_field(
        settings.cloudant_db_matching, "user_id", current_user["_id"]
    )

    if not results:
        return {
            "message": "No matching results found. Run POST /matching/run first.",
            "matched": [],
        }

    # Sort by overall_score descending
    results.sort(
        key=lambda x: x.get("scores", {}).get("overall_score", 0),
        reverse=True,
    )

    return {
        "total": len(results),
        "matched": [{k: v for k, v in r.items() if k != "_rev"} for r in results],
    }


@router.get("/compare")
def compare_opportunities(
    ids: str = Query(..., description="Comma-separated opportunity IDs"),
    current_user: dict = Depends(get_current_user),
):
    """
    Compare 2–4 opportunities side by side.
    Returns key fields for direct comparison.

    Example: ?ids=opp_startup-india-seed-fund,opp_birac-bionest
    """
    id_list = [i.strip() for i in ids.split(",") if i.strip()]

    if len(id_list) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least 2 comma-separated opportunity IDs.",
        )
    if len(id_list) > 4:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Compare at most 4 opportunities at a time.",
        )

    comparison = []
    for opp_id in id_list:
        doc = cloudant_service.get_document(settings.cloudant_db_opportunities, opp_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Opportunity '{opp_id}' not found.",
            )
        comparison.append({
            "opportunity_id": doc["_id"],
            "title": doc.get("title", ""),
            "organization": doc.get("organization", ""),
            "funding_type": doc.get("funding_type", ""),
            "funding_amount_min_inr": doc.get("funding_amount_min_inr"),
            "funding_amount_max_inr": doc.get("funding_amount_max_inr"),
            "eligible_domains": doc.get("eligible_domains", []),
            "eligible_stages": doc.get("eligible_stages", []),
            "eligible_locations": doc.get("eligible_locations", []),
            "deadline": doc.get("deadline"),
            "is_rolling": doc.get("is_rolling", False),
            "required_documents": doc.get("required_documents", []),
            "mandatory_conditions": doc.get("mandatory_conditions", []),
            "application_url": doc.get("application_url", ""),
            "last_verified": doc.get("last_verified", ""),
        })

    return {"comparison": comparison}


@router.get("/deadlines")
def get_deadline_summary(current_user: dict = Depends(get_current_user)):
    """
    Return all opportunities categorized by deadline urgency.
    Uses the DeadlineMonitoringAgent — no Granite calls.
    """
    from app.core.orchestrator import AgentOrchestrator
    orchestrator = AgentOrchestrator()
    return orchestrator.get_deadlines(user_id=current_user["_id"])
