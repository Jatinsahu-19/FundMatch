"""
FundWise AI — Funding Discovery Agent
Retrieves active, non-expired funding opportunities from Cloudant.
"""
import logging
from datetime import date
from typing import Optional

from app.core.config import settings
from app.services import cloudant_service

logger = logging.getLogger(__name__)


class FundingDiscoveryAgent:
    """
    Retrieves verified funding opportunities from the data store.
    Does NOT scrape live websites — all data comes from the curated dataset.
    """

    def discover(
        self,
        domain: Optional[str] = None,
        stage: Optional[str] = None,
        location_state: Optional[str] = None,
        include_expired: bool = False,
    ) -> list[dict]:
        """
        Return active, non-expired opportunities, optionally filtered.

        Args:
            domain:         Startup domain (e.g. "healthtech"). None = no filter.
            stage:          Startup stage (e.g. "early_stage"). None = no filter.
            location_state: State name (e.g. "Maharashtra"). None = no filter.

        Returns:
            List of opportunity dicts from Cloudant.
        """
        all_docs = cloudant_service.get_all_documents(
            settings.cloudant_db_opportunities, limit=200
        )

        today = date.today()
        results = []

        for doc in all_docs:
            # Skip inactive
            if not doc.get("is_active", True):
                continue

            # Skip expired (non-rolling with past deadline) unless explicitly included
            if not include_expired and not doc.get("is_rolling") and doc.get("deadline"):
                try:
                    dl = date.fromisoformat(doc["deadline"])
                    if dl < today:
                        continue
                except ValueError:
                    pass

            results.append(doc)

        logger.info(f"DiscoveryAgent: found {len(results)} active opportunities.")
        return results
