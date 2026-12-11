"""
FundWise AI — Opportunities Routes
Serves funding opportunity data from Cloudant with filtering and search.

Endpoints:
  GET /api/v1/opportunities              — List all active opportunities
  GET /api/v1/opportunities/deadlines    — Upcoming deadlines
  GET /api/v1/opportunities/search       — Keyword search via ChromaDB
  GET /api/v1/opportunities/{id}         — Single opportunity detail
"""
import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.core.config import settings
from app.services import cloudant_service
from app.services.embedding_service import embed_text

router = APIRouter()
logger = logging.getLogger(__name__)


def _clean_opportunity(doc: dict) -> dict:
    """Remove internal Cloudant fields before returning to client."""
    return {k: v for k, v in doc.items() if k not in ("_rev",)}


@router.get("")
def list_opportunities(
    domain: Optional[str] = Query(None, description="Filter by domain e.g. healthtech"),
    stage: Optional[str] = Query(None, description="Filter by startup stage e.g. early_stage"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=50),
):
    """
    List all active funding opportunities.
    Optionally filter by domain and/or startup stage.
    """
    skip = (page - 1) * limit
    all_docs = cloudant_service.get_all_documents(
        settings.cloudant_db_opportunities, limit=200, skip=0
    )

    # Filter: active only
    results = [d for d in all_docs if d.get("is_active", True)]

    # Filter: domain match
    if domain:
        results = [
            d for d in results
            if "all" in d.get("eligible_domains", [])
            or domain.lower() in d.get("eligible_domains", [])
        ]

    # Filter: stage match
    if stage:
        results = [
            d for d in results
            if "all" in d.get("eligible_stages", [])
            or stage.lower() in d.get("eligible_stages", [])
        ]

    total = len(results)
    paginated = results[skip: skip + limit]

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "results": [_clean_opportunity(d) for d in paginated],
    }


@router.get("/deadlines")
def get_deadlines():
    """
    Return opportunities sorted by upcoming deadline.
    Rolling opportunities (no fixed deadline) are listed separately.
    Includes expired opportunities.
    """
    from datetime import date
    today = date.today()

    all_docs = cloudant_service.get_all_documents(
        settings.cloudant_db_opportunities, limit=200
    )
    # Include all active (don't filter out expired for deadline tracking)
    active = [d for d in all_docs if d.get("is_active", True)]

    with_deadline = []
    rolling = []

    for doc in active:
        # Create full opportunity object with deadline info
        opp = {k: v for k, v in doc.items() if k not in ("_rev",)}
        
        if doc.get("is_rolling"):
            opp["days_remaining"] = None
            opp["is_expired"] = False
            opp["deadline_status"] = "rolling"
            rolling.append(opp)
        elif doc.get("deadline"):
            try:
                dl = date.fromisoformat(doc["deadline"])
                days_remaining = (dl - today).days
                opp["days_remaining"] = days_remaining
                opp["is_expired"] = days_remaining < 0
                opp["deadline_status"] = "expired" if days_remaining < 0 else "active"
                with_deadline.append(opp)
            except ValueError:
                opp["days_remaining"] = None
                opp["is_expired"] = False
                opp["deadline_status"] = "rolling"
                rolling.append(opp)
        else:
            opp["days_remaining"] = None
            opp["is_expired"] = False
            opp["deadline_status"] = "rolling"
            rolling.append(opp)

    # Sort by days_remaining ascending (soonest first)
    with_deadline.sort(key=lambda x: x["days_remaining"] if x["days_remaining"] is not None else 999999)

    return {
        "opportunities": with_deadline + rolling,
        "summary": {
            "total": len(with_deadline) + len(rolling),
            "expiring_soon": len([o for o in with_deadline if o["days_remaining"] is not None and 0 <= o["days_remaining"] <= 7]),
            "upcoming": len([o for o in with_deadline if o["days_remaining"] is not None and 7 < o["days_remaining"] <= 30]),
            "future": len([o for o in with_deadline if o["days_remaining"] is not None and o["days_remaining"] > 30]),
            "rolling": len(rolling),
            "expired": len([o for o in with_deadline if o["is_expired"]]),
            "urgent": len([o for o in with_deadline if o["days_remaining"] is not None and 0 <= o["days_remaining"] <= 7]),
        }
    }


@router.get("/search")
def search_opportunities(
    q: str = Query(..., min_length=3, description="Search query"),
    limit: int = Query(5, ge=1, le=20),
):
    """
    Semantic search using ChromaDB vector similarity.
    Returns the most relevant opportunities for the given query.
    """
    try:
        import chromadb
        chroma_client = chromadb.PersistentClient(
            path=settings.chroma_persist_directory
        )
        collection = chroma_client.get_collection("opportunities")
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Search index not ready. Run load_data.py first. ({e})",
        )

    # Embed the query and search
    query_embedding = embed_text(q)
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(limit, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    # Fetch full opportunity details from Cloudant
    items = []
    for i, opp_id in enumerate(results["ids"][0]):
        doc = cloudant_service.get_document(settings.cloudant_db_opportunities, opp_id)
        if doc:
            items.append({
                **_clean_opportunity(doc),
                "relevance_score": round(1 - results["distances"][0][i], 4),
            })

    return {
        "query": q,
        "total": len(items),
        "results": items,
    }


@router.get("/{opportunity_id}")
def get_opportunity(opportunity_id: str):
    """Get full details of a single funding opportunity."""
    doc = cloudant_service.get_document(
        settings.cloudant_db_opportunities, opportunity_id
    )
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Opportunity '{opportunity_id}' not found.",
        )
    return _clean_opportunity(doc)
