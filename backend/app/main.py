"""
FundMatch — FastAPI Application Entry Point
Wires together all routers, middleware, and startup events.
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.api.routes import health, auth, startups, opportunities, matching, proposals
from app.services import cloudant_service

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan handler.
    Code before 'yield' runs on startup.
    Code after 'yield' runs on shutdown.
    """
    # ── Startup ───────────────────────────────────────────────────────────────
    logger.info("FundMatch backend starting up...")
    logger.info(f"Environment: {settings.app_env}")

    # Create Cloudant databases if they do not exist yet
    try:
        cloudant_service.initialize_databases()
        logger.info("Cloudant databases ready.")
    except Exception as e:
        logger.error(f"Failed to initialize Cloudant databases: {e}")
        # Do not crash the server — health endpoint will report the error

    # Build the RAG vector store in the background so the first question is fast
    import threading
    from app.services import retrieval_service
    threading.Thread(target=retrieval_service.warm_up, daemon=True).start()

    logger.info("FundMatch backend ready.")
    yield

    # ── Shutdown ──────────────────────────────────────────────────────────────
    logger.info("FundMatch backend shutting down.")


# ── App Instance ──────────────────────────────────────────────────────────────
app = FastAPI(
    title="FundMatch",
    description=(
        "Agentic AI-powered funding finder for Indian startups. "
        "Discover government grants, evaluate eligibility, and generate proposal drafts."
    ),
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",       # Swagger UI at http://localhost:8000/docs
    redoc_url="/redoc",     # ReDoc at http://localhost:8000/redoc
)

# ── CORS Middleware ───────────────────────────────────────────────────────────
# Allows the React frontend (running on a different port) to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Exception Handlers ─────────────────────────────────────────────────────────


@app.exception_handler(RuntimeError)
async def runtime_error_handler(_: Request, exc: RuntimeError):
    """Return a JSON 503 (with CORS headers) instead of a bare 500 for service setup errors."""
    logger.error(f"Service error: {exc}")
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(cloudant_service.ServiceUnavailable)
async def service_unavailable_handler(_: Request, exc: cloudant_service.ServiceUnavailable):
    """Return a clean 503 JSON instead of a 500 traceback when Cloudant is not configured."""
    return JSONResponse(
        status_code=503,
        content={"detail": str(exc) or "Database not configured: set CLOUDANT_URL and CLOUDANT_API_KEY"},
    )


# ── API Routers ───────────────────────────────────────────────────────────────
API_PREFIX = "/api/v1"

app.include_router(health.router,        prefix=f"{API_PREFIX}/health",        tags=["Health"])
app.include_router(auth.router,          prefix=f"{API_PREFIX}/auth",           tags=["Authentication"])
app.include_router(startups.router,      prefix=f"{API_PREFIX}/startups",       tags=["Startup Profile"])
app.include_router(opportunities.router, prefix=f"{API_PREFIX}/opportunities",  tags=["Opportunities"])
app.include_router(matching.router,      prefix=f"{API_PREFIX}/matching",       tags=["Matching"])
app.include_router(proposals.router,     prefix=f"{API_PREFIX}/proposals",      tags=["Proposals"])


@app.get("/", include_in_schema=False)
def root():
    """Root redirect — points to the API docs."""
    return {
        "message": "FundMatch API is running.",
        "docs": "/docs",
        "health": "/api/v1/health",
    }
