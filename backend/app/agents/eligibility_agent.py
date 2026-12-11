"""
FundWise AI — Eligibility Evaluation Agent
Checks whether a startup meets a funding opportunity's eligibility requirements.

Order of checks:
  1. Mandatory conditions (deterministic) — immediate not_eligible if any fail
  2. Stage check (deterministic)
  3. Domain check (deterministic)
  4. Location check (deterministic)
  5. Incorporation check (deterministic)
  6. Free-text criteria (Granite-assisted, Phase 5)
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class EligibilityEvaluationAgent:

    def evaluate(self, startup: dict, opportunity: dict) -> dict:
        """
        Evaluate eligibility of a startup for one opportunity.

        Returns:
            dict with keys:
              - status: "eligible" | "possibly_eligible" | "not_eligible" | "insufficient_info"
              - mandatory_failed: list of failed mandatory conditions
              - passed_checks: int
              - total_checks: int
              - explanation: plain-language summary
              - details: list of per-check results
        """
        details = []
        mandatory_failed = []

        # ── 1. Mandatory conditions ───────────────────────────────────────────
        mandatory_results = []
        for condition in opportunity.get("mandatory_conditions", []):
            result = self._check_mandatory(startup, condition)
            details.append({"check": condition, "type": "mandatory", **result})
            mandatory_results.append(result)
            if result["passed"] is False:
                mandatory_failed.append(condition)

        if mandatory_failed:
            return {
                "status": "not_eligible",
                "mandatory_failed": mandatory_failed,
                "passed_checks": 0,
                "total_checks": len(opportunity.get("eligibility_criteria", [])),
                "explanation": (
                    f"Not eligible: failed mandatory condition — "
                    f"{mandatory_failed[0]}"
                ),
                "details": details,
            }

        # ── 2. Stage check ────────────────────────────────────────────────────
        stage_result = self._check_stage(startup, opportunity)
        details.append({"check": "startup_stage", "type": "deterministic", **stage_result})

        # ── 3. Domain check ───────────────────────────────────────────────────
        domain_result = self._check_domain(startup, opportunity)
        details.append({"check": "domain", "type": "deterministic", **domain_result})

        # ── 4. Location check ─────────────────────────────────────────────────
        location_result = self._check_location(startup, opportunity)
        details.append({"check": "location", "type": "deterministic", **location_result})

        # ── 5. Incorporation check ────────────────────────────────────────────
        incorporation_result = self._check_incorporation(startup, opportunity)
        details.append({"check": "incorporation", "type": "deterministic", **incorporation_result})

        # ── 6. Free-text criteria (Granite-assisted) ──────────────────────────
        free_text_results = []
        for criterion in opportunity.get("eligibility_criteria", []):
            if self._is_deterministic(criterion):
                # Simple structural criteria already captured above — skip
                continue
            ft_result = self._check_free_text(startup, criterion)
            details.append({"check": criterion[:80], "type": "granite", **ft_result})
            free_text_results.append(ft_result)

        # ── Compute final status ──────────────────────────────────────────────
        # Include mandatory condition results in final status computation
        all_checks = mandatory_results + [stage_result, domain_result, location_result, incorporation_result] + free_text_results
        passed = sum(1 for c in all_checks if c.get("passed") is True)
        total = len(all_checks)

        # Collect any failed or uncertain checks
        failed = [c for c in all_checks if c.get("passed") is False]
        uncertain = [c for c in all_checks if c.get("passed") is None]

        if failed:
            status = "not_eligible"
            explanation = f"Does not meet {len(failed)} eligibility condition(s)."
        elif uncertain:
            status = "possibly_eligible" if passed > 0 else "insufficient_info"
            explanation = f"Meets {passed}/{total} confirmed conditions. {len(uncertain)} condition(s) need verification."
        else:
            status = "eligible"
            explanation = f"Appears to meet all {total} eligibility conditions."

        return {
            "status": status,
            "mandatory_failed": [],
            "passed_checks": passed,
            "total_checks": total,
            "explanation": explanation,
            "details": details,
        }

    # ── Private check methods ─────────────────────────────────────────────────

    def _check_mandatory(self, startup: dict, condition: str) -> dict:
        """
        Deterministic check for mandatory conditions.
        Currently checks DPIIT recognition and MSME classification specifically.
        """
        condition_lower = condition.lower()
        if "dpiit" in condition_lower:
            is_dpiit = startup.get("incorporation_status") == "dpiit_recognized"
            return {
                "passed": is_dpiit,
                "message": "DPIIT recognized" if is_dpiit else "DPIIT recognition required but not confirmed",
            }
        
        # Check for MSME / Micro / Small Enterprise mandatory conditions
        if any(kw in condition_lower for kw in ["msme", "micro enterprise", "small enterprise", "micro or small", "msme definition"]):
            msme_classification = startup.get("msme_classification")
            investment = startup.get("investment_in_plant_machinery_inr")
            turnover = startup.get("annual_turnover_inr")
            udyam = startup.get("udyam_registration_number")
            
            # Check if startup has MSME classification data
            if not msme_classification:
                # Try to auto-classify if investment and turnover are provided
                if investment is not None and turnover is not None:
                    msme_classification = self._classify_msme(investment, turnover)
                    # Store for reference (not persisted)
                    startup["msme_classification"] = msme_classification
            
            if msme_classification in ("micro", "small"):
                return {
                    "passed": True,
                    "message": f"Qualifies as {msme_classification.capitalize()} Enterprise under MSME definition (Investment: Rs {investment:,}, Turnover: Rs {turnover:,})",
                }
            elif msme_classification == "medium":
                return {
                    "passed": False,
                    "message": f"Classified as Medium Enterprise - CGTMSE covers only Micro & Small Enterprises (Investment: Rs {investment:,}, Turnover: Rs {turnover:,})",
                }
            elif msme_classification == "none":
                return {
                    "passed": False,
                    "message": f"Exceeds MSME limits - not a Micro or Small Enterprise (Investment: Rs {investment:,}, Turnover: Rs {turnover:,})",
                }
            else:
                # Missing MSME data - flag as uncertain with clear explanation
                missing_fields = []
                if investment is None:
                    missing_fields.append("investment in plant & machinery/equipment")
                if turnover is None:
                    missing_fields.append("annual turnover")
                if udyam is None:
                    missing_fields.append("Udyam Registration Number")
                
                return {
                    "passed": None,
                    "message": (
                        f"MSME classification cannot be verified — missing: {', '.join(missing_fields)}. "
                        f"CGTMSE requires Micro or Small Enterprise classification per MSME Act."
                    ),
                }
        
        # For other mandatory conditions, flag as uncertain (requires human check)
        return {"passed": None, "message": f"Manual verification required: {condition[:60]}"}

    def _classify_msme(self, investment_inr: int, turnover_inr: int) -> str:
        """
        Classify enterprise per MSME Act 2006 (revised 2020).
        Micro:    Investment <= 1 Cr  AND Turnover <= 5 Cr
        Small:    Investment <= 10 Cr AND Turnover <= 50 Cr
        Medium:   Investment <= 50 Cr AND Turnover <= 250 Cr
        Above Medium: exceeds Medium limits
        """
        # Convert to crores for comparison
        inv_cr = investment_inr / 1_00_00_000
        turn_cr = turnover_inr / 1_00_00_000
        
        if inv_cr <= 1 and turn_cr <= 5:
            return "micro"
        elif inv_cr <= 10 and turn_cr <= 50:
            return "small"
        elif inv_cr <= 50 and turn_cr <= 250:
            return "medium"
        else:
            return "none"

    def _check_stage(self, startup: dict, opportunity: dict) -> dict:
        """Check if startup stage is in the opportunity's eligible stages."""
        eligible_stages = opportunity.get("eligible_stages", [])
        startup_stage = startup.get("stage", "")
        if "all" in eligible_stages or startup_stage in eligible_stages:
            return {"passed": True, "message": f"Stage '{startup_stage}' is eligible"}
        return {"passed": False, "message": f"Stage '{startup_stage}' not in {eligible_stages}"}

    def _check_domain(self, startup: dict, opportunity: dict) -> dict:
        """Check if startup domain is in the opportunity's eligible domains."""
        eligible_domains = opportunity.get("eligible_domains", [])
        startup_domain = startup.get("domain", "")
        if "all" in eligible_domains or startup_domain in eligible_domains:
            return {"passed": True, "message": f"Domain '{startup_domain}' is eligible"}
        return {"passed": False, "message": f"Domain '{startup_domain}' not in {eligible_domains}"}

    def _check_location(self, startup: dict, opportunity: dict) -> dict:
        """Check if startup location is covered by the opportunity."""
        eligible_locations = opportunity.get("eligible_locations", [])
        startup_state = startup.get("location", {}).get("state", "")
        if "all_india" in eligible_locations or startup_state in eligible_locations:
            return {"passed": True, "message": f"Location '{startup_state}' is covered"}
        return {"passed": False, "message": f"Location '{startup_state}' not covered by {eligible_locations}"}

    def _check_incorporation(self, startup: dict, opportunity: dict) -> dict:
        """Check if the startup has the required incorporation status."""
        # Most schemes accept any registered entity — only flag if explicitly required
        inc_status = startup.get("incorporation_status", "not_incorporated")
        if inc_status == "not_incorporated":
            # Check if scheme requires registration
            criteria_text = " ".join(opportunity.get("eligibility_criteria", [])).lower()
            if "registered" in criteria_text or "incorporated" in criteria_text:
                return {"passed": None, "message": "Scheme may require registered entity — verify incorporation status"}
        return {"passed": True, "message": f"Incorporation status: {inc_status}"}

    def _is_deterministic(self, criterion: str) -> bool:
        """
        Returns True if the criterion is a simple structural check
        already handled by the deterministic methods above.
        """
        criterion_lower = criterion.lower()
        deterministic_keywords = ["dpiit", "stage", "domain", "location", "state", "india"]
        return any(kw in criterion_lower for kw in deterministic_keywords)

    def _check_free_text(self, startup: dict, criterion: str) -> dict:
        """
        Use Granite to check a free-text eligibility criterion.
        Falls back to 'cannot_determine' if Granite is unavailable.
        """
        try:
            from app.services.granite_service import check_eligibility
            startup_desc = (
                f"{startup.get('startup_name', 'Startup')} is a "
                f"{startup.get('domain', 'technology')} startup at "
                f"{startup.get('stage', 'early')} stage. "
                f"{startup.get('business_description', '')[:300]}"
            )
            result = check_eligibility(startup_desc, criterion)
            passed_map = {
                "satisfied": True,
                "possibly_satisfied": None,
                "not_satisfied": False,
                "cannot_determine": None,
            }
            return {
                "passed": passed_map.get(result["result"], None),
                "message": result["explanation"],
                "granite_result": result["result"],
            }
        except Exception as e:
            logger.warning(f"Granite eligibility check failed: {e}")
            return {"passed": None, "message": f"Could not verify: {criterion[:60]}"}
