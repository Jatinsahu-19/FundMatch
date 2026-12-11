"""
FundWise AI — Application Configuration
Reads all settings from environment variables using Pydantic BaseSettings.
Phase 1: Config class defined. Values come from .env file.
"""
import logging
from pathlib import Path

from pydantic_settings import BaseSettings
from pydantic import Field

# Load backend/.env relative to this file, not the process cwd — otherwise
# starting uvicorn from the repo root silently misses all secrets.
_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ENV_FILE = _BACKEND_DIR / ".env"


class Settings(BaseSettings):
    # ── IBM watsonx.ai ────────────────────────────────────────────
    ibm_watsonx_api_key: str = Field(default="", alias="IBM_WATSONX_API_KEY")
    ibm_watsonx_project_id: str = Field(default="", alias="IBM_WATSONX_PROJECT_ID")
    ibm_watsonx_url: str = Field(default="https://eu-gb.ml.cloud.ibm.com", alias="IBM_WATSONX_URL")
    ibm_granite_model_id: str = Field(default="meta-llama/llama-3-3-70b-instruct", alias="IBM_GRANITE_MODEL_ID")

    # ── IBM Cloudant ──────────────────────────────────────────────
    cloudant_url: str = Field(default="", alias="CLOUDANT_URL")
    cloudant_api_key: str = Field(default="", alias="CLOUDANT_API_KEY")
    cloudant_db_prefix: str = Field(default="fundwise", alias="CLOUDANT_DB_PREFIX")

    # ── IBM Cloud Object Storage ──────────────────────────────────
    cos_api_key: str = Field(default="", alias="COS_API_KEY")
    cos_instance_crn: str = Field(default="", alias="COS_INSTANCE_CRN")
    cos_bucket_name: str = Field(default="fundwise-documents", alias="COS_BUCKET_NAME")
    cos_endpoint: str = Field(
        default="https://s3.eu-gb.cloud-object-storage.appdomain.cloud",
        alias="COS_ENDPOINT"
    )

    # ── Application Security ──────────────────────────────────────
    jwt_secret_key: str = Field(default="", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_expiry_minutes: int = Field(default=60, alias="JWT_EXPIRY_MINUTES")

    # ── Application Settings ──────────────────────────────────────
    app_env: str = Field(default="development", alias="APP_ENV")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    cors_origins: str = Field(
        default=(
            "http://localhost:5173,http://127.0.0.1:5173,"
            "http://localhost:5174,http://127.0.0.1:5174,"
            "http://localhost:5175,http://127.0.0.1:5175"
        ),
        alias="CORS_ORIGINS",
    )

    # ── ChromaDB ──────────────────────────────────────────────────
    chroma_persist_directory: str = Field(default="./chroma_db", alias="CHROMA_PERSIST_DIRECTORY")

    # ── Logging ───────────────────────────────────────────────────
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    @property
    def chroma_path(self) -> str:
        """Absolute ChromaDB persist path.

        A relative CHROMA_PERSIST_DIRECTORY (default ./chroma_db) is resolved
        against the backend/ directory, NOT the process cwd. Previously it
        resolved against cwd, so starting uvicorn from frontend/ pointed at
        an empty store and RAG failed with "collection not found".
        """
        p = Path(self.chroma_persist_directory)
        if not p.is_absolute():
            p = _BACKEND_DIR / p
        return str(p)

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a list, stripping trailing slashes."""
        origins = []
        for origin in self.cors_origins.split(","):
            origin = origin.strip()
            if origin:
                # Strip trailing slashes for consistent matching
                origin = origin.rstrip("/")
                origins.append(origin)
        return origins

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Fail fast in production when JWT_SECRET_KEY is empty
        if self.app_env == "production" and not self.jwt_secret_key:
            logger = logging.getLogger(__name__)
            logger.critical(
                "APP_ENV=production but JWT_SECRET_KEY is empty. "
                "Set JWT_SECRET_KEY before deploying to production."
            )

    @property
    def cloudant_db_users(self) -> str:
        return f"{self.cloudant_db_prefix}_users"

    @property
    def cloudant_db_startups(self) -> str:
        return f"{self.cloudant_db_prefix}_startup_profiles"

    @property
    def cloudant_db_opportunities(self) -> str:
        return f"{self.cloudant_db_prefix}_funding_opportunities"

    @property
    def cloudant_db_saved(self) -> str:
        return f"{self.cloudant_db_prefix}_saved_opportunities"

    @property
    def cloudant_db_applications(self) -> str:
        return f"{self.cloudant_db_prefix}_applications"

    @property
    def cloudant_db_matching(self) -> str:
        return f"{self.cloudant_db_prefix}_matching_results"

    class Config:
        env_file = str(_ENV_FILE)
        env_file_encoding = "utf-8"
        populate_by_name = True


# Single shared instance — import this everywhere
settings = Settings()
