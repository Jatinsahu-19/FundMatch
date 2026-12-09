"""
FundWise AI — Opportunity Matching Agent
Scores and ranks funding opportunities by relevance to a startup profile.

Scoring weights (from project design):
  Domain match:       25%
  Stage match:        25%
  Eligibility match:  30%
  Location match:     10%
  Funding range:      10%

Rule: mandatory_failed → eligibility_match = 0.0 regardless of other scores.
"""
import logging

logger = logging.getLogger(__name__)

# Scoring weights — must sum to 1.0
WEIGHTS = {
    "domain":      0.25,
    "stage":       0.25,
    "eligibility": 0.30,
    "location":    0.10,
    "funding":     0.10,
}


class OpportunityMatchingAgent:

    def rank(
        self,
        startup: dict,
        opportunities: list[dict],
        eligibility_results: list[dict],
    ) -> list[dict]:
        """
        Score and rank all opportunities for a startup.

        Args:
            startup:              Startup profile dict.
            opportunities:        List of opportunity dicts from Cloudant.
            eligibility_results:  Parallel list from EligibilityEvaluationAgent.evaluate().
                                  Must be same length and order as opportunities.

        Returns:
            List of matching result dicts, sorted by overall_score descending.
        """
        scored = []
        for opp, elig in zip(opportunities, eligibility_results):
            result = self._score_one(startup, opp, elig)
            scored.append(result)

        # Sort by overall_score descending
        scored.sort(key=lambda x: x["scores"]["overall_score"], reverse=True)
        logger.info(f"MatchingAgent: ranked {len(scored)} opportunities.")
        return scored

    def _score_one(self, startup: dict, opp: dict, elig: dict) -> dict:
        """Compute all scores for one opportunity."""

        # ── Domain score ──────────────────────────────────────────────────────
        eligible_domains = opp.get("eligible_domains", [])
        startup_domain = startup.get("domain", "")
        domain_score = 1.0 if ("all" in eligible_domains or startup_domain in eligible_domains) else 0.0

        # ── Stage score ───────────────────────────────────────────────────────
        eligible_stages = opp.get("eligible_stages", [])
        startup_stage = startup.get("stage", "")
        stage_score = 1.0 if ("all" in eligible_stages or startup_stage in eligible_stages) else 0.0

        # ── Location score ────────────────────────────────────────────────────
        eligible_locations = opp.get("eligible_locations", [])
        startup_state = startup.get("location", {}).get("state", "")
        if "all_india" in eligible_locations:
            location_score = 1.0
        elif startup_state in eligible_locations:
            location_score = 1.0
        else:
            location_score = 0.0

        # ── Funding range score ───────────────────────────────────────────────
        funding_score = self._funding_score(startup, opp)

        # ── Eligibility score ─────────────────────────────────────────────────
        # Mandatory failure → 0.0
        if elig.get("mandatory_failed"):
            eligibility_score = 0.0
        else:
            total = elig.get("total_checks", 0)
            passed = elig.get("passed_checks", 0)
            eligibility_score = (passed / total) if total > 0 else 0.5

        # ── Overall weighted score ────────────────────────────────────────────
        overall = (
            domain_score      * WEIGHTS["domain"] +
            stage_score       * WEIGHTS["stage"] +
            eligibility_score * WEIGHTS["eligibility"] +
            location_score    * WEIGHTS["location"] +
            funding_score     * WEIGHTS["funding"]
        )

        return {
            "opportunity_id": opp["_id"],
            "opportunity_title": opp.get("title", ""),
            "opportunity_organization": opp.get("organization", ""),
            "opportunity_url": opp.get("application_url", ""),
            "eligibility_status": elig.get("status", "insufficient_info"),
            "mandatory_failed": elig.get("mandatory_failed", []),
            "eligibility_explanation": elig.get("explanation", ""),
            "scores": {
                "domain_match":       round(domain_score, 4),
                "stage_match":        round(stage_score, 4),
                "eligibility_match":  round(eligibility_score, 4),
                "location_match":     round(location_score, 4),
                "funding_range_match": round(funding_score, 4),
                "overall_score":      round(overall, 4),
            },
        }

    def _funding_score(self, startup: dict, opp: dict) -> float:
        """
        Score based on whether the startup's funding requirement
        falls within the opportunity's min-max range.
        """
        required = startup.get("funding_requirement_inr", 0)
        min_amt = opp.get("funding_amount_min_inr")
        max_amt = opp.get("funding_amount_max_inr")

        if not required:
            return 0.5  # Unknown requirement — neutral score

        if min_amt is None and max_amt is None:
            return 0.5  # Opportunity has no stated amount

        if max_amt and required <= max_amt:
            if min_amt is None or required >= min_amt:
                return 1.0   # Within range
            return 0.7       # Below minimum but within max
        if max_amt and required > max_amt:
            # Above maximum — partial credit (the scheme may still be worth applying)
            ratio = max_amt / required
            return round(max(0.1, ratio * 0.5), 4)

        return 0.5
