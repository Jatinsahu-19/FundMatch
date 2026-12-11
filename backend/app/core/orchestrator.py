"""
FundWise AI — Agent Orchestrator
Coordinates all agents and returns unified responses for the API layer.

Three workflows:
  run_matching()       — Full discovery + eligibility + matching + deadlines
  generate_proposal()  — Load profile + opportunity, call ProposalAgent
  get_deadlines()      — Discovery + DeadlineAgent
"""
import logging
import uuid
from datetime import datetime, timezone

from app.core.config import settings
from app.services import cloudant_service
from app.agents.discovery_agent import FundingDiscoveryAgent
from app.agents.eligibility_agent import EligibilityEvaluationAgent
from app.agents.matching_agent import OpportunityMatchingAgent
from app.agents.deadline_agent import DeadlineMonitoringAgent
from app.agents.proposal_agent import ProposalGenerationAgent

logger = logging.getLogger(__name__)


class AgentOrchestrator:

    def __init__(self):
        self.discovery = FundingDiscoveryAgent()
        self.eligibility = EligibilityEvaluationAgent()
        self.matching = OpportunityMatchingAgent()
        self.deadline = DeadlineMonitoringAgent()
        self.proposal = ProposalGenerationAgent()

    def run_matching(self, user_id: str) -> dict:
        """
        Full matching workflow for a user's startup profile.

        Flow:
          1. Load startup profile from Cloudant
          2. Discover active opportunities
          3. Evaluate eligibility for each opportunity
          4. Score and rank all opportunities
          5. Categorize deadlines
          6. Cache results in Cloudant
          7. Return ranked, annotated response

        Returns:
            dict with startup_id, matched list (ranked), deadline_summary
        """
        # Step 1 — Load startup profile
        profiles = cloudant_service.query_by_field(
            settings.cloudant_db_startups, "user_id", user_id
        )
        if not profiles:
            raise ValueError("No startup profile found. Create one first.")
        startup = profiles[0]
        startup_id = startup["_id"]

        # Step 2 — Discover opportunities
        opportunities = self.discovery.discover()
        if not opportunities:
            return {
                "startup_id": startup_id,
                "total_opportunities": 0,
                "matched": [],
                "deadline_summary": {},
                "message": "No active opportunities found in the database.",
            }

        # Step 3 — Evaluate eligibility for each opportunity
        eligibility_results = []
        for opp in opportunities:
            elig = self.eligibility.evaluate(startup, opp)
            eligibility_results.append(elig)

        # Step 4 — Score and rank
        ranked = self.matching.rank(startup, opportunities, eligibility_results)

        # Step 5 — Deadline categorization
        deadline_summary = self.deadline.categorize(opportunities)

        # Step 6 — Cache results in Cloudant
        self._save_matching_results(user_id, startup_id, ranked)

        return {
            "startup_id": startup_id,
            "startup_name": startup.get("startup_name", ""),
            "total_opportunities": len(opportunities),
            "matched": ranked,
            "deadline_summary": deadline_summary["summary"],
        }

    def get_deadlines(self, user_id: str) -> dict:
        """
        Fetch and categorize all opportunities by deadline urgency.
        Does not require a startup profile.
        """
        opportunities = self.discovery.discover(include_expired=True)
        return self.deadline.categorize(opportunities)

    def _save_matching_results(
        self,
        user_id: str,
        startup_id: str,
        ranked: list[dict],
    ) -> None:
        """Cache the top matching results in Cloudant for quick retrieval."""
        cloudant_service.ensure_database_exists(settings.cloudant_db_matching)
        now = datetime.now(timezone.utc).isoformat()

        for result in ranked[:10]:  # Cache top 10 only
            doc_id = f"match_{uuid.uuid4().hex}"
            doc = {
                "type": "matching_result",
                "user_id": user_id,
                "startup_id": startup_id,
                "computed_at": now,
                **result,
            }
            try:
                cloudant_service.create_document(
                    settings.cloudant_db_matching, doc_id, doc
                )
            except Exception as e:
                logger.warning(f"Could not cache matching result: {e}")
