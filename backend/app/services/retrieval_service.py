"""
FundWise AI — Retrieval Service (RAG)
Retrieves the most relevant funding opportunities from ChromaDB
based on semantic similarity to a startup profile or query.
"""
import logging
from typing import List, Optional

logger = logging.getLogger(__name__)

# Shared ChromaDB client (lazy-loaded)
_chroma_client = None
_collection = None


def _get_collection():
    """Return the ChromaDB opportunities collection, creating client if needed."""
    global _chroma_client, _collection
    if _collection is None:
        import chromadb
        from app.core.config import settings
        _chroma_client = chromadb.PersistentClient(path=settings.chroma_path)
        try:
            _collection = _chroma_client.get_collection("opportunities")
        except Exception:
            # Reset cached client so a later call (e.g. after load_data.py
            # populated the store) retries with a fresh client instead of
            # being stuck on the empty store created by the failed attempt.
            _chroma_client = None
            _collection = None
            raise RuntimeError(
                "ChromaDB 'opportunities' collection not found. "
                "Run: python load_data.py"
            )
    return _collection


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
