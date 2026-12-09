"""
FundWise AI — Health Check Routes
Tests connectivity to all services and returns their status.
"""
import logging
from fastapi import APIRouter

from app.core.config import settings
from app.services import cloudant_service

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("")
def health_check():
    """Basic health check — always returns 200 if the backend is running."""
    return {
        "status": "ok",
        "version": "0.1.0",
        "phase": "3 - Backend Foundation",
    }


@router.get("/services")
def services_health():
    """
    Check connectivity to all IBM Cloud services and ChromaDB.
    Returns individual status for each service.
    """
    results = {}

    # ── Cloudant ──────────────────────────────────────────────────────────────
    try:
        from ibmcloudant.cloudant_v1 import CloudantV1
        client = cloudant_service.get_client()
        info = client.get_server_information().get_result()
        results["cloudant"] = {
            "status": "connected",
            "version": info.get("version", "unknown"),
        }
    except Exception as e:
        logger.error(f"Cloudant health check failed: {e}")
        results["cloudant"] = {"status": "error", "detail": str(e)[:100]}

    # ── watsonx.ai ────────────────────────────────────────────────────────────
    try:
        from ibm_watsonx_ai import APIClient, Credentials
        credentials = Credentials(
            url=settings.ibm_watsonx_url,
            api_key=settings.ibm_watsonx_api_key,
        )
        client = APIClient(
            credentials=credentials,
            project_id=settings.ibm_watsonx_project_id,
        )
        # Light check — just verify the client initializes without error
        _ = client.foundation_models.TextModels
        results["watsonx_ai"] = {"status": "connected"}
    except Exception as e:
        logger.error(f"watsonx.ai health check failed: {e}")
        results["watsonx_ai"] = {"status": "error", "detail": str(e)[:100]}

    # ── ChromaDB ──────────────────────────────────────────────────────────────
    try:
        import chromadb
        chroma_client = chromadb.PersistentClient(
            path=settings.chroma_persist_directory
        )
        chroma_client.list_collections()
        results["chromadb"] = {"status": "ready"}
    except Exception as e:
        logger.error(f"ChromaDB health check failed: {e}")
        results["chromadb"] = {"status": "error", "detail": str(e)[:100]}

    # ── Overall status ────────────────────────────────────────────────────────
    all_ok = all(v.get("status") in ("connected", "ready") for v in results.values())

    return {
        "overall": "ok" if all_ok else "degraded",
        "services": results,
    }
