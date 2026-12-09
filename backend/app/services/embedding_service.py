"""
FundWise AI — Embedding Service
Generates text embeddings for funding opportunities.

Uses sentence-transformers (free, local) as the primary embedding model.
IBM Granite embedding can be substituted in Phase 5 when watsonx.ai quota is confirmed.
"""
import logging
from typing import List

logger = logging.getLogger(__name__)

# Lazy-loaded model — only initialized when first needed
_model = None


def get_embedding_model():
    """Load the sentence-transformers model (cached after first load)."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        logger.info("Loading embedding model: all-MiniLM-L6-v2 ...")
        _model = SentenceTransformer("all-MiniLM-L6-v2")
        logger.info("Embedding model loaded.")
    return _model


def embed_text(text: str) -> List[float]:
    """
    Generate an embedding vector for a single text string.

    Args:
        text: The text to embed.

    Returns:
        List of floats representing the embedding vector (384 dimensions).
    """
    model = get_embedding_model()
    embedding = model.encode(text, normalize_embeddings=True)
    return embedding.tolist()


def embed_opportunity(opportunity: dict) -> str:
    """
    Build a rich text representation of a funding opportunity for embedding.
    Combines the most semantically meaningful fields into one document.

    Args:
        opportunity: A funding opportunity dict from sample_opportunities.json.

    Returns:
        A plain-text string ready for embedding.
    """
    parts = [
        f"Title: {opportunity.get('title', '')}",
        f"Organization: {opportunity.get('organization', '')}",
        f"Ministry: {opportunity.get('ministry', '')}",
        f"Type: {opportunity.get('funding_type', '')}",
        f"Eligible domains: {', '.join(opportunity.get('eligible_domains', []))}",
        f"Eligible stages: {', '.join(opportunity.get('eligible_stages', []))}",
        f"Eligibility criteria: {' | '.join(opportunity.get('eligibility_criteria', []))}",
        f"Tags: {', '.join(opportunity.get('tags', []))}",
    ]
    return "\n".join(parts)
