"""
FundWise AI — Data Loader Script
Loads funding opportunities from sample_opportunities.json into:
  1. IBM Cloudant (fundwise_funding_opportunities database)
  2. ChromaDB (local vector store for RAG similarity search)

Usage:
    cd C:\\Users\\JATIN\\OneDrive\\Desktop\\FundWise-AI\\backend
    venv\\Scripts\\activate
    python load_data.py

Run this once after Phase 4 setup, and again whenever sample_opportunities.json is updated.
"""

import json
import logging
import os
import sys
from pathlib import Path

# ── Load .env ─────────────────────────────────────────────────────────────────
env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip())

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ── Load the JSON file ────────────────────────────────────────────────────────
DATA_FILE = Path(__file__).parent.parent / "data" / "sample_opportunities.json"

if not DATA_FILE.exists():
    logger.error(f"Data file not found: {DATA_FILE}")
    sys.exit(1)

with open(DATA_FILE, encoding="utf-8") as f:
    opportunities = json.load(f)

# Filter out any entries that are still placeholders
opportunities = [
    opp for opp in opportunities
    if "PLACEHOLDER" not in str(opp.get("eligibility_criteria", []))
    and opp.get("last_verified", "YYYY-MM-DD") != "YYYY-MM-DD"
]

logger.info(f"Loaded {len(opportunities)} verified opportunities from {DATA_FILE.name}")

# ── Step 1: Load into Cloudant ────────────────────────────────────────────────
logger.info("\n--- Loading into IBM Cloudant ---")

from app.services.cloudant_service import ensure_database_exists, create_document, get_document
from app.core.config import settings
from ibm_cloud_sdk_core import ApiException

ensure_database_exists(settings.cloudant_db_opportunities)

cloudant_success = 0
cloudant_skipped = 0

for opp in opportunities:
    opp_id = opp["_id"]
    # Remove comment fields before storing
    clean_opp = {k: v for k, v in opp.items() if not k.startswith("_comment")}

    # Check if already exists
    existing = get_document(settings.cloudant_db_opportunities, opp_id)
    if existing:
        logger.info(f"  [SKIP] Already exists: {opp_id}")
        cloudant_skipped += 1
        continue

    try:
        create_document(settings.cloudant_db_opportunities, opp_id, clean_opp)
        logger.info(f"  [OK]   Loaded: {opp['title'][:60]}")
        cloudant_success += 1
    except ApiException as e:
        logger.error(f"  [FAIL] {opp_id}: {e}")

logger.info(f"Cloudant: {cloudant_success} loaded, {cloudant_skipped} skipped.")

# ── Step 2: Load into ChromaDB ────────────────────────────────────────────────
logger.info("\n--- Loading into ChromaDB ---")

import chromadb
from app.services.embedding_service import embed_opportunity, embed_text

chroma_dir = os.environ.get("CHROMA_PERSIST_DIRECTORY", "./chroma_db")
chroma_client = chromadb.PersistentClient(path=chroma_dir)

# Get or create the opportunities collection
collection = chroma_client.get_or_create_collection(
    name="opportunities",
    metadata={"description": "FundWise AI funding opportunities for RAG search"},
)

chroma_success = 0
chroma_skipped = 0

for opp in opportunities:
    opp_id = opp["_id"]

    # Check if already in ChromaDB
    existing = collection.get(ids=[opp_id])
    if existing["ids"]:
        logger.info(f"  [SKIP] Already in ChromaDB: {opp_id}")
        chroma_skipped += 1
        continue

    # Build the text document and embed it
    text_doc = embed_opportunity(opp)
    embedding = embed_text(text_doc)

    # Build metadata for filtering
    metadata = {
        "opportunity_id": opp_id,
        "title": opp.get("title", ""),
        "funding_type": opp.get("funding_type", ""),
        "is_rolling": str(opp.get("is_rolling", True)),
        "is_active": str(opp.get("is_active", True)),
        "source_url": opp.get("official_source_url", ""),
        "last_verified": opp.get("last_verified", ""),
        "domains": ",".join(opp.get("eligible_domains", [])),
        "stages": ",".join(opp.get("eligible_stages", [])),
    }

    collection.add(
        ids=[opp_id],
        embeddings=[embedding],
        documents=[text_doc],
        metadatas=[metadata],
    )
    logger.info(f"  [OK]   Embedded: {opp['title'][:60]}")
    chroma_success += 1

logger.info(f"ChromaDB: {chroma_success} embedded, {chroma_skipped} skipped.")

# ── Summary ───────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print(f"Data loading complete.")
print(f"  Cloudant : {cloudant_success} new, {cloudant_skipped} already existed")
print(f"  ChromaDB : {chroma_success} new, {chroma_skipped} already existed")
print(f"  Total opportunities in collection: {collection.count()}")
print("=" * 60)
