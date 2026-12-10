"""
FundWise AI — Health Check Routes
Tests connectivity to all services and returns their status.
Never returns secret values.
"""
import logging
from fastapi import APIRouter

from app.core.config import settings
from app.services import cloudant_service

router = APIRouter()
logger = logging.getLogger(__name__)

# Required environment variables for the backend to function
_REQUIRED_VARS = [
    "CLOUDANT_URL",
    "CLOUDANT_API_KEY",
    "JWT_SECRET_KEY",
]


def _missing_vars() -> list[str]:
    """Return names of required env vars that are empty, without exposing values."""
    missing = []
    for var in _REQUIRED_VARS:
        if not getattr(settings, var.lower(), ""):
            missing.append(var)
    return missing


@router.get("")
def health_check():
    """Basic health check — returns 200 if backend is running, lists missing config."""
    missing = _missing_vars()
    return {
        "status": "ok" if not missing else "degraded",
        "version": "0.1.0",
        "phase": "3 - Backend Foundation",
        "missing_config": missing,
    }


@router.get("/services")
def services_health():
    """
    Check connectivity to all IBM Cloud services and ChromaDB.
    Returns individual status for each service. Never exposes secret values.
    """
    results = {}

    # ── Configuration ─────────────────────────────────────────────────────────
    missing = _missing_vars()
    results["configuration"] = {
        "status": "ok" if not missing else "error",
        "detail": f"Missing required vars: {', '.join(missing)}" if missing else None,
    }

    # ── Cloudant ──────────────────────────────────────────────────────────────
    if not settings.cloudant_url or not settings.cloudant_api_key:
        results["cloudant"] = {
            "status": "not_configured",
            "detail": "CLOUDANT_URL and/or CLOUDANT_API_KEY not set",
        }
    else:
        try:
            client = cloudant_service.get_client()
            info = client.get_server_information().get_result()
            results["cloudant"] = {
                "status": "connected",
                "version": info.get("version", "unknown"),
            }
        except Exception as e:
            logger.error(f"Cloudant health check failed: {e}")
            results["cloudant"] = {
                "status": "error",
                "detail": "Cloudant connection failed",
            }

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
        _ = client.foundation_models.TextModels
        results["watsonx_ai"] = {"status": "connected"}
    except Exception as e:
        logger.error(f"watsonx.ai health check failed: {e}")
        results["watsonx_ai"] = {"status": "error", "detail": "watsonx.ai connection failed"}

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
        results["chromadb"] = {"status": "error", "detail": "ChromaDB connection failed"}

    # ── Overall status ────────────────────────────────────────────────────────
    all_ok = all(v.get("status") in ("connected", "ready", "ok") for v in results.values())

    return {
        "overall": "ok" if all_ok else "degraded",
        "services": results,
    }
