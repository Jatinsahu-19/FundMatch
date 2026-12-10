"""
FundWise AI — IBM Cloudant Service
Handles all database operations: creating databases, CRUD on documents.

Each Cloudant "database" is equivalent to a table/collection.
Documents are JSON objects with _id and _rev fields managed by Cloudant.
"""
import logging
from typing import Optional

from ibmcloudant.cloudant_v1 import CloudantV1, Document
from ibm_cloud_sdk_core.authenticators import IAMAuthenticator
from ibm_cloud_sdk_core import ApiException

from app.core.config import settings

logger = logging.getLogger(__name__)


class ServiceUnavailable(Exception):
    """Raised when Cloudant is not configured or unreachable."""


def _cloudant_configured() -> bool:
    """Return True only when both CLOUDANT_URL and CLOUDANT_API_KEY are set."""
    return bool(settings.cloudant_url and settings.cloudant_api_key)


def get_cloudant_client() -> CloudantV1:
    """
    Create and return an authenticated Cloudant client.
    Raises ServiceUnavailable if CLOUDANT_URL or CLOUDANT_API_KEY is empty.
    """
    if not _cloudant_configured():
        missing = []
        if not settings.cloudant_url:
            missing.append("CLOUDANT_URL")
        if not settings.cloudant_api_key:
            missing.append("CLOUDANT_API_KEY")
        logger.warning(
            "Cloudant client not configured — missing: %s. "
            "All database calls will return 503.",
            ", ".join(missing),
        )
        raise ServiceUnavailable(
            f"Database not configured: set {', '.join(missing)}"
        )
    authenticator = IAMAuthenticator(settings.cloudant_api_key)
    client = CloudantV1(authenticator=authenticator)
    client.set_service_url(settings.cloudant_url)
    return client


# Single shared client instance
_client: Optional[CloudantV1] = None


def get_client() -> CloudantV1:
    """Return the shared Cloudant client, creating it if needed."""
    global _client
    if _client is None:
        _client = get_cloudant_client()
    return _client


def ensure_database_exists(db_name: str) -> None:
    """
    Create a Cloudant database if it does not already exist.
    Safe to call multiple times — will not raise if DB already exists.
    Raises ServiceUnavailable if Cloudant is not configured.
    """
    if not _cloudant_configured():
        raise ServiceUnavailable(
            "Database not configured: set CLOUDANT_URL and CLOUDANT_API_KEY"
        )
    client = get_client()
    try:
        client.put_database(db=db_name).get_result()
        logger.info(f"Database created: {db_name}")
    except ApiException as e:
        if e.status_code == 412:
            # 412 = Precondition Failed = database already exists — this is fine
            logger.debug(f"Database already exists: {db_name}")
        else:
            logger.error(f"Failed to create database {db_name}: {e}")
            raise


def initialize_databases() -> None:
    """
    Ensure all required Cloudant databases exist.
    Called once when the FastAPI app starts up.
    Never crashes startup — logs a warning if Cloudant is not configured.
    """
    if not _cloudant_configured():
        missing = []
        if not settings.cloudant_url:
            missing.append("CLOUDANT_URL")
        if not settings.cloudant_api_key:
            missing.append("CLOUDANT_API_KEY")
        logger.warning(
            "Cloudant not configured — missing: %s. "
            "Skipping database initialization. All DB calls will return 503.",
            ", ".join(missing),
        )
        return

    databases = [
        settings.cloudant_db_users,
        settings.cloudant_db_startups,
        settings.cloudant_db_opportunities,
        settings.cloudant_db_saved,
        settings.cloudant_db_applications,
        settings.cloudant_db_matching,
    ]
    for db_name in databases:
        try:
            ensure_database_exists(db_name)
        except ServiceUnavailable:
            # Already logged by ensure_database_exists
            return
        except ApiException as e:
            logger.error(
                "Failed to ensure database %s exists: %s", db_name, str(e)[:200]
            )
    logger.info("All Cloudant databases initialized.")


# ── CRUD Operations ───────────────────────────────────────────────────────────

def _require_client() -> CloudantV1:
    """Return the shared client or raise ServiceUnavailable if not configured."""
    if not _cloudant_configured():
        raise ServiceUnavailable(
            "Database not configured: set CLOUDANT_URL and CLOUDANT_API_KEY"
        )
    return get_client()


def create_document(db_name: str, doc_id: str, data: dict) -> dict:
    """
    Create a new document in Cloudant.

    Args:
        db_name: The database name (e.g. settings.cloudant_db_users)
        doc_id:  The document _id (e.g. "usr_abc123")
        data:    The document fields (without _id — we add it here)

    Returns:
        The created document with _id and _rev.

    Raises:
        ServiceUnavailable if Cloudant is not configured.
        ApiException if creation fails (e.g. duplicate _id).
    """
    client = _require_client()
    document = Document(**{**data, "_id": doc_id})
    result = client.post_document(db=db_name, document=document).get_result()
    return {**data, "_id": result["id"], "_rev": result["rev"]}


def get_document(db_name: str, doc_id: str) -> Optional[dict]:
    """
    Fetch a single document by its _id.

    Returns:
        The document dict, or None if not found.

    Raises:
        ServiceUnavailable if Cloudant is not configured.
    """
    client = _require_client()
    try:
        result = client.get_document(db=db_name, doc_id=doc_id).get_result()
        return result
    except ApiException as e:
        if e.status_code == 404:
            return None
        raise


def update_document(db_name: str, doc_id: str, data: dict) -> dict:
    """
    Update an existing document. Requires _rev for optimistic concurrency.

    Args:
        db_name: Database name.
        doc_id:  Document _id.
        data:    Full updated document fields (must include _rev).

    Returns:
        Updated document with new _rev.

    Raises:
        ServiceUnavailable if Cloudant is not configured.
    """
    client = _require_client()
    document = Document(**{**data, "_id": doc_id})
    result = client.post_document(db=db_name, document=document).get_result()
    return {**data, "_id": result["id"], "_rev": result["rev"]}


def query_by_field(db_name: str, field: str, value: str) -> list[dict]:
    """
    Query documents using Cloudant's _find endpoint (Mango query).
    Uses a simple equality selector.

    Args:
        db_name: Database name.
        field:   Field name to match (e.g. "email", "user_id").
        value:   Value to match.

    Returns:
        List of matching documents.

    Raises:
        ServiceUnavailable if Cloudant is not configured.
    """
    client = _require_client()
    try:
        result = client.post_find(
            db=db_name,
            selector={field: {"$eq": value}},
            limit=100,
        ).get_result()
        return result.get("docs", [])
    except ApiException as e:
        logger.error(f"Query failed on {db_name} where {field}={value}: {e}")
        return []


def get_all_documents(db_name: str, limit: int = 50, skip: int = 0) -> list[dict]:
    """
    Fetch all documents from a database with pagination.

    Returns:
        List of documents (without design documents).

    Raises:
        ServiceUnavailable if Cloudant is not configured.
    """
    client = _require_client()
    try:
        result = client.post_all_docs(
            db=db_name,
            include_docs=True,
            limit=limit,
            skip=skip,
        ).get_result()
        # Filter out Cloudant design documents (their _id starts with "_design/")
        docs = [
            row["doc"]
            for row in result.get("rows", [])
            if not row["id"].startswith("_design/")
        ]
        return docs
    except ApiException as e:
        logger.error(f"Failed to fetch all docs from {db_name}: {e}")
        return []
