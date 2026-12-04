"""
FundWise AI — FastAPI Application Entry Point
Phase 1: Placeholder only. Logic will be added in Phase 3.
"""
from fastapi import FastAPI

app = FastAPI(
    title="FundWise AI",
    description="Agentic AI-powered funding finder for Indian startups",
    version="0.1.0",
)


@app.get("/api/v1/health")
def health_check():
    return {"status": "ok", "phase": "1 - skeleton"}
