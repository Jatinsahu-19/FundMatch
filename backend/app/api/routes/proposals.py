"""
FundWise AI — Proposals Routes
Handles AI-generated proposal draft creation and management.

Endpoints:
  POST /api/v1/proposals/generate    — Generate a proposal draft using Granite
  GET  /api/v1/proposals             — List all proposals for current user
  GET  /api/v1/proposals/{id}        — Get a single proposal
  PUT  /api/v1/proposals/{id}        — Save human-edited version
  POST /api/v1/proposals/ask         — Ask a funding question (RAG + Granite)
"""
import uuid
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel

from app.core.config import settings
from app.services import cloudant_service
from app.api.dependencies import get_current_user

router = APIRouter()
logger = logging.getLogger(__name__)


# ── Request / Response Models ─────────────────────────────────────────────────

class GenerateProposalRequest(BaseModel):
    startup_id: str
    opportunity_id: str


class AskRequest(BaseModel):
    question: str
    top_k: int = 3


def _require_granite_configured():
    """Return a 503 response detail when watsonx.ai env vars are missing.

    Prevents the cryptic SDK error (``api_key value cannot be ''``) and
    prevents saving proposals whose sections are all ``[ERROR: ...]``.
    """
    missing = []
    if not settings.ibm_watsonx_api_key:
        missing.append("IBM_WATSONX_API_KEY")
    if not settings.ibm_watsonx_project_id:
        missing.append("IBM_WATSONX_PROJECT_ID")
    if missing:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "IBM watsonx.ai is not configured: set "
                + ", ".join(missing)
                + " in backend/.env and restart the backend."
            ),
        )


def _valid_source_url(value) -> str | None:
    """Return value only when it is a real http(s) URL from retrieved metadata."""
    if isinstance(value, str) and value.strip().startswith(("http://", "https://")):
        return value.strip()
    return None


def _build_sources(retrieved: list[dict]) -> list[dict]:
    """Build frontend source entries from retrieved ChromaDB documents.

    One entry per retrieved document, using only stored metadata — titles,
    organization, and source URL are never invented. ``url`` is None when
    the document has no valid http(s) source URL, so the UI shows the
    title instead of a link.
    """
    sources = []
    for r in retrieved:
        metadata = r.get("metadata") or {}
        sources.append({
            "id": r.get("opportunity_id"),
            "title": r.get("title") or metadata.get("title") or r.get("opportunity_id"),
            "organization": metadata.get("organization") or None,
            "url": _valid_source_url(metadata.get("source_url")),
            "score": r.get("score"),
        })
    return sources


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/ask")
def ask_funding_question(
    body: AskRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Ask a question about funding opportunities using RAG + IBM Granite.
    Retrieves relevant opportunities from ChromaDB and grounds Granite's answer.

    Example questions:
    - "Which schemes are suitable for a healthtech early-stage startup?"
    - "What documents do I need for the SISFS scheme?"
    - "What is the maximum funding available for biotech startups?"
    """
    from app.services.retrieval_service import retrieve_relevant_opportunities, build_rag_context
    from app.services.granite_service import answer_with_rag

    _require_granite_configured()

    # Retrieve relevant opportunities from ChromaDB
    try:
        retrieved = retrieve_relevant_opportunities(
            query_text=body.question,
            top_k=body.top_k,
        )
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Knowledge base unavailable: {e}",
        )

    if not retrieved:
        return {
            "question": body.question,
            "answer": "No funding opportunities found in the knowledge base. Please run load_data.py first.",
            "sources": [],
            "retrieved_opportunities": [],
        }

    rag_context = build_rag_context(retrieved)

    # Get startup profile for personalization (optional — does not fail if missing)
    startup_context = None
    try:
        profiles = cloudant_service.query_by_field(
            settings.cloudant_db_startups, "user_id", current_user["_id"]
        )
        if profiles:
            p = profiles[0]
            startup_context = (
                f"Startup: {p.get('startup_name', 'Unknown')}, "
                f"Domain: {p.get('domain', 'Unknown')}, "
                f"Stage: {p.get('stage', 'Unknown')}, "
                f"Location: {p.get('location', {}).get('state', 'India')}"
            )
    except Exception:
        pass

    try:
        result = answer_with_rag(
            question=body.question,
            rag_context=rag_context,
            startup_context=startup_context,
        )
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )
    if result["answer"].startswith("Unable to generate answer:"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=result["answer"].removeprefix("Unable to generate answer: ").strip(),
        )

    return {
        "question": body.question,
        "answer": result["answer"],
        # Authoritative sources come from the retrieved documents' metadata,
        # one per document, so the displayed count matches len(sources).
        "sources": _build_sources(retrieved),
        "retrieved_opportunities": [
            {"id": r["opportunity_id"], "title": r["title"], "score": r["score"]}
            for r in retrieved
        ],
    }


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_proposal(
    body: GenerateProposalRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Generate a full proposal draft using IBM Granite.
    Requires a startup profile and an opportunity ID.

    WARNING: AI-generated content requires human review before use.
    """
    from app.services.granite_service import generate_proposal_section

    _require_granite_configured()

    user_id = current_user["_id"]

    # Load startup profile
    startup = cloudant_service.get_document(settings.cloudant_db_startups, body.startup_id)
    if not startup or startup.get("user_id") != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Startup profile not found.",
        )

    # Load opportunity
    opportunity = cloudant_service.get_document(
        settings.cloudant_db_opportunities, body.opportunity_id
    )
    if not opportunity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Opportunity '{body.opportunity_id}' not found.",
        )

    # Generate each section
    logger.info(f"Generating proposal for {body.opportunity_id} — user {user_id}")
    sections = ["startup_summary", "problem_statement", "proposed_solution",
                "project_description", "funding_justification"]

    proposal_content = {}
    for section in sections:
        logger.info(f"  Generating: {section}")
        text = generate_proposal_section(
            section_name=section,
            opportunity=opportunity,
            startup_profile=startup,
        )
        if text.startswith("[ERROR"):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=text.removeprefix("[ERROR: Could not generate this section — ")
                .removesuffix("]")
                .strip(),
            )
        proposal_content[section] = text

    # Save to Cloudant
    app_id = f"app_{uuid.uuid4().hex}"
    now = datetime.now(timezone.utc).isoformat()
    app_doc = {
        "type": "application",
        "user_id": user_id,
        "startup_id": body.startup_id,
        "opportunity_id": body.opportunity_id,
        "proposal_content": proposal_content,
        "generation_metadata": {
            "model_used": settings.ibm_granite_model_id,
            "generated_at": now,
            "human_reviewed": False,
            "review_notes": None,
        },
        "status": "draft",
        "created_at": now,
        "updated_at": now,
        "warning": "THIS IS AN AI-GENERATED DRAFT. Review and edit all content before use.",
    }

    cloudant_service.ensure_database_exists(settings.cloudant_db_applications)
    created = cloudant_service.create_document(
        settings.cloudant_db_applications, app_id, app_doc
    )

    return {**{k: v for k, v in created.items() if k != "_rev"}}


@router.get("")
def list_proposals(current_user: dict = Depends(get_current_user)):
    """List all proposal drafts for the authenticated user."""
    cloudant_service.ensure_database_exists(settings.cloudant_db_applications)
    all_apps = cloudant_service.query_by_field(
        settings.cloudant_db_applications, "user_id", current_user["_id"]
    )
    return {
        "total": len(all_apps),
        "proposals": [{k: v for k, v in a.items() if k != "_rev"} for a in all_apps],
    }


@router.get("/{proposal_id}")
def get_proposal(
    proposal_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Get a single proposal draft."""
    doc = cloudant_service.get_document(settings.cloudant_db_applications, proposal_id)
    if not doc or doc.get("user_id") != current_user["_id"]:
        raise HTTPException(status_code=404, detail="Proposal not found.")
    return {k: v for k, v in doc.items() if k != "_rev"}


@router.put("/{proposal_id}")
def update_proposal(
    proposal_id: str,
    body: dict,
    current_user: dict = Depends(get_current_user),
):
    """
    Save human-edited proposal content.
    Set human_reviewed: true in generation_metadata to mark as reviewed.
    """
    doc = cloudant_service.get_document(settings.cloudant_db_applications, proposal_id)
    if not doc or doc.get("user_id") != current_user["_id"]:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    updated = {
        **doc,
        **body,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "status": "reviewed" if body.get("generation_metadata", {}).get("human_reviewed") else doc.get("status", "draft"),
    }
    result = cloudant_service.update_document(
        settings.cloudant_db_applications, proposal_id, updated
    )
    return {k: v for k, v in result.items() if k != "_rev"}
