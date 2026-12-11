#!/usr/bin/env python
"""
FundWise AI — Data Loading Script
Loads sample funding opportunities into Cloudant and ChromaDB.

Usage:
    python load_data.py

Requirements:
    - IBM Cloudant credentials in .env (CLOUDANT_URL, CLOUDANT_API_KEY)
    - ChromaDB will be created locally at backend/chroma_db (absolute path via settings.chroma_path, independent of cwd)
    - IBM watsonx.ai credentials optional for local testing (will use sentence-transformers for embeddings)
"""
import os
import sys
import json
import logging
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

# Load .env file if it exists
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / "backend" / ".env")
except ImportError:
    pass

from app.core.config import settings
from app.services import cloudant_service
from app.services.embedding_service import embed_text, embed_opportunity
from app.services.retrieval_service import _get_collection, _chroma_client

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)


def load_sample_opportunities():
    """Load the sample opportunities JSON file."""
    data_path = Path(__file__).parent / "data" / "sample_opportunities.json"
    if not data_path.exists():
        logger.error(f"Sample data file not found: {data_path}")
        return []
    
    with open(data_path, "r", encoding="utf-8") as f:
        opportunities = json.load(f)
    
    logger.info(f"Loaded {len(opportunities)} sample opportunities from {data_path}")
    return opportunities


def load_into_cloudant(opportunities):
    """Load opportunities into Cloudant database."""
    if not settings.cloudant_url or not settings.cloudant_api_key:
        logger.warning("Cloudant not configured (CLOUDANT_URL/CLOUDANT_API_KEY missing). Skipping Cloudant load.")
        return False
    
    try:
        cloudant_service.ensure_database_exists(settings.cloudant_db_opportunities)
        
        for opp in opportunities:
            doc_id = opp["_id"]
            # Remove _id from the document data (Cloudant will use it as _id)
            data = {k: v for k, v in opp.items() if k != "_id"}
            
            try:
                cloudant_service.create_document(settings.cloudant_db_opportunities, doc_id, data)
                logger.info(f"  Created: {doc_id}")
            except Exception as e:
                # Document might already exist
                if "409" in str(e) or "conflict" in str(e).lower():
                    logger.info(f"  Already exists: {doc_id}")
                else:
                    logger.error(f"  Failed to create {doc_id}: {e}")
        
        logger.info("Cloudant load complete.")
        return True
        
    except Exception as e:
        logger.error(f"Cloudant load failed: {e}")
        return False


def load_into_chromadb(opportunities):
    """Load opportunities into ChromaDB for RAG retrieval."""
    try:
        import chromadb
        
        # Create/get the persistent client
        chroma_client = chromadb.PersistentClient(path=settings.chroma_path)
        
        # Delete existing collection if it exists (for clean reload)
        try:
            chroma_client.delete_collection("opportunities")
            logger.info("Deleted existing 'opportunities' collection.")
        except Exception:
            pass
        
        # Create new collection
        collection = chroma_client.create_collection("opportunities")
        logger.info("Created new 'opportunities' collection.")
        
        # Prepare documents for batch insert
        ids = []
        documents = []
        metadatas = []
        
        for opp in opportunities:
            opp_id = opp["_id"]
            
            # Create rich text for embedding
            doc_text = embed_opportunity(opp)
            
            # Metadata for filtering and source attribution
            metadata = {
                "title": opp.get("title", ""),
                "organization": opp.get("organization", ""),
                "ministry": opp.get("ministry", ""),
                "funding_type": opp.get("funding_type", ""),
                "funding_amount_min_inr": opp.get("funding_amount_min_inr") or 0,
                "funding_amount_max_inr": opp.get("funding_amount_max_inr") or 0,
                "eligible_domains": ",".join(opp.get("eligible_domains", [])),
                "eligible_stages": ",".join(opp.get("eligible_stages", [])),
                "eligible_locations": ",".join(opp.get("eligible_locations", [])),
                "source_url": opp.get("official_source_url", opp.get("application_url", "")),
                "last_verified": opp.get("last_verified", ""),
                "tags": ",".join(opp.get("tags", [])),
            }
            
            ids.append(opp_id)
            documents.append(doc_text)
            metadatas.append(metadata)
        
        # Generate embeddings
        logger.info(f"Generating embeddings for {len(documents)} opportunities...")
        embeddings = [embed_text(doc) for doc in documents]
        
        # Batch insert
        collection.add(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=embeddings,
        )
        
        logger.info(f"ChromaDB load complete. Collection count: {collection.count()}")
        return True
        
    except Exception as e:
        logger.error(f"ChromaDB load failed: {e}")
        return False


def main():
    logger.info("=" * 60)
    logger.info("FundWise AI — Data Loading Script")
    logger.info("=" * 60)
    
    # Load sample data
    opportunities = load_sample_opportunities()
    if not opportunities:
        logger.error("No opportunities to load. Exiting.")
        sys.exit(1)
    
    # Load into Cloudant (if configured)
    cloudant_ok = load_into_cloudant(opportunities)
    
    # Load into ChromaDB (always runs locally)
    chromadb_ok = load_into_chromadb(opportunities)
    
    logger.info("=" * 60)
    logger.info("SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Cloudant:  {'OK' if cloudant_ok else 'SKIPPED/FAILED'}")
    logger.info(f"ChromaDB:  {'OK' if chromadb_ok else 'FAILED'}")
    
    if not chromadb_ok:
        logger.error("ChromaDB load failed. AI features will not work.")
        sys.exit(1)
    
    if not cloudant_ok:
        logger.warning("Cloudant not configured. Some features may be limited.")
    
    logger.info("Data loading complete!")


if __name__ == "__main__":
    main()