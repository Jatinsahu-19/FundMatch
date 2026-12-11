"""
FundWise AI — Retrieval Service (RAG)
Retrieves the most relevant funding opportunities from ChromaDB
based on semantic similarity to a startup profile or query.
"""
import json
import logging
import threading
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger(__name__)

# Shared ChromaDB client (lazy-loaded)
_chroma_client = None
_collection = None


_lock = threading.Lock()
_DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "sample_opportunities.json"


def _build_collection(client):
    """Build the 'opportunities' collection from the bundled sample data."""
    from app.services.embedding_service import embed_text, embed_opportunity

    if not _DATA_FILE.exists():
        raise RuntimeError(f"Opportunity data file not found: {_DATA_FILE}")
    opportunities = json.loads(_DATA_FILE.read_text(encoding="utf-8"))
    logger.info("Building ChromaDB 'opportunities' collection (%d items)...", len(opportunities))

    collection = client.get_or_create_collection("opportunities")
    docs = [embed_opportunity(o) for o in opportunities]
    collection.upsert(
        ids=[o["_id"] for o in opportunities],
        documents=docs,
        embeddings=[embed_text(d) for d in docs],
        metadatas=[{
            "title": o.get("title", ""),
            "organization": o.get("organization", ""),
            "ministry": o.get("ministry", ""),
            "funding_type": o.get("funding_type", ""),
            "funding_amount_min_inr": o.get("funding_amount_min_inr") or 0,
            "funding_amount_max_inr": o.get("funding_amount_max_inr") or 0,
            "eligible_domains": ",".join(o.get("eligible_domains", [])),
            "eligible_stages": ",".join(o.get("eligible_stages", [])),
            "eligible_locations": ",".join(o.get("eligible_locations", [])),
            "source_url": o.get("official_source_url", o.get("application_url", "")),
            "last_verified": o.get("last_verified", ""),
            "tags": ",".join(o.get("tags", [])),
        } for o in opportunities],
    )
    return collection


def _get_collection():
    """Return the ChromaDB opportunities collection, building it on first use if missing."""
    global _chroma_client, _collection
    if _collection is None:
        with _lock:
            if _collection is None:
                import chromadb
                from app.core.config import settings
                _chroma_client = chromadb.PersistentClient(path=settings.chroma_persist_directory)
                try:
                    col = _chroma_client.get_collection("opportunities")
                    if col.count() == 0:
                        col = _build_collection(_chroma_client)
                except Exception:
                    col = _build_collection(_chroma_client)
                _collection = col
    return _collection


def warm_up():
    """Build/load the collection ahead of the first request (run in a background thread)."""
    try:
        _get_collection()
        logger.info("ChromaDB collection ready.")
    except Exception as e:
        logger.error(f"ChromaDB warm-up failed: {e}")


def retrieve_relevant_opportunities(
    query_text: str,
    top_k: int = 3,
    filter_domain: Optional[str] = None,
    filter_stage: Optional[str] = None,
) -> List[dict]:
    """
    Retrieve the top-k most semantically similar opportunities for a query.

    Args:
        query_text:    Free-text query or startup description.
        top_k:         Number of results to return.
        filter_domain: Optional domain filter (e.g. "healthtech").
        filter_stage:  Optional stage filter (e.g. "early_stage").

    Returns:
        List of dicts with keys: opportunity_id, title, text, score, metadata.
    """
    from app.services.embedding_service import embed_text

    collection = _get_collection()
    total = collection.count()
    if total == 0:
        return []

    # Build ChromaDB where filter
    where = None
    if filter_domain and filter_stage:
        where = {
            "$or": [
                {"domains": {"$contains": filter_domain}},
                {"domains": {"$contains": "all"}},
            ]
        }
    elif filter_domain:
        where = {
            "$or": [
                {"domains": {"$contains": filter_domain}},
                {"domains": {"$contains": "all"}},
            ]
        }

    query_embedding = embed_text(query_text)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, total),
        include=["documents", "metadatas", "distances"],
        where=where,
    )

    retrieved = []
    for i, opp_id in enumerate(results["ids"][0]):
        retrieved.append({
            "opportunity_id": opp_id,
            "title": results["metadatas"][0][i].get("title", ""),
            "text": results["documents"][0][i],
            "score": round(1 - results["distances"][0][i], 4),
            "metadata": results["metadatas"][0][i],
        })

    return retrieved


def build_rag_context(retrieved: List[dict]) -> str:
    """
    Format retrieved opportunity chunks into a context block
    to be injected into the Granite prompt.

    Args:
        retrieved: Output from retrieve_relevant_opportunities().

    Returns:
        A formatted string ready for inclusion in a prompt.
    """
    if not retrieved:
        return "No relevant funding opportunities found in the knowledge base."

    lines = ["RELEVANT FUNDING OPPORTUNITIES (from verified sources):\n"]
    for i, item in enumerate(retrieved, 1):
        lines.append(f"[{i}] {item['title']}")
        lines.append(f"Source: {item['metadata'].get('source_url', 'N/A')}")
        lines.append(f"Verified: {item['metadata'].get('last_verified', 'N/A')}")
        lines.append(item["text"])
        lines.append("")  # blank line between entries

    return "\n".join(lines)
