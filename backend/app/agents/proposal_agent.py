"""
FundWise AI — Proposal Generation Agent
Wraps granite_service.generate_proposal_section to generate
a complete 5-section proposal draft for a given startup + opportunity.
"""
import logging
import uuid
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

PROPOSAL_SECTIONS = [
    "startup_summary",
    "problem_statement",
    "proposed_solution",
    "project_description",
    "funding_justification",
]


class ProposalGenerationAgent:

    def generate(self, startup: dict, opportunity: dict) -> dict:
        """
        Generate a complete proposal draft using IBM Granite.

        Args:
            startup:     Startup profile dict.
            opportunity: Funding opportunity dict.

        Returns:
            dict with proposal_content (5 sections), generation_metadata, and warning.
        """
        from app.services.granite_service import generate_proposal_section
        from app.core.config import settings

        logger.info(
            f"ProposalAgent: generating for {opportunity.get('_id')} "
            f"/ startup {startup.get('startup_name', 'unknown')}"
        )

        content = {}
        for section in PROPOSAL_SECTIONS:
            logger.info(f"  Generating section: {section}")
            content[section] = generate_proposal_section(
                section_name=section,
                opportunity=opportunity,
                startup_profile=startup,
            )

        return {
            "proposal_content": content,
            "generation_metadata": {
                "model_used": settings.ibm_granite_model_id,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "human_reviewed": False,
                "review_notes": None,
            },
            "warning": (
                "THIS IS AN AI-GENERATED DRAFT. "
                "All content must be reviewed and approved by a human "
                "before submission. Do not submit without review."
            ),
        }
