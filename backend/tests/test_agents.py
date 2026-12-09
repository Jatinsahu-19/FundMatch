"""
FundWise AI — Agent Unit Tests (Phase 8)
Tests the EligibilityEvaluationAgent and OpportunityMatchingAgent
using pure Python — no network, no Cloudant, no Granite calls.

Run with:
    cd backend
    python -m pytest tests/test_agents.py -v
"""
import pytest
from app.agents.eligibility_agent import EligibilityEvaluationAgent
from app.agents.matching_agent import OpportunityMatchingAgent, WEIGHTS


# ─────────────────────────────────────────────────────────────────
#  Shared fixtures
# ─────────────────────────────────────────────────────────────────

@pytest.fixture
def eligibility_agent():
    return EligibilityEvaluationAgent()


@pytest.fixture
def matching_agent():
    return OpportunityMatchingAgent()


# A startup that is DPIIT-recognized, early_stage, all-india, fintech
@pytest.fixture
def good_startup():
    return {
        "startup_name": "TestPay",
        "domain": "fintech",
        "stage": "early_stage",
        "location": {"city": "Pune", "state": "Maharashtra"},
        "funding_requirement_inr": 3_000_000,
        "incorporation_status": "dpiit_recognized",
        "business_description": "A fintech startup building payment infrastructure for rural India.",
    }


# SISFS scheme — mandatory: DPIIT recognized, all stages up to early_stage
@pytest.fixture
def sisfs_opportunity():
    return {
        "_id": "opp_startup-india-seed-fund",
        "title": "Startup India Seed Fund Scheme (SISFS)",
        "organization": "Startup India",
        "eligible_domains": ["all"],
        "eligible_stages": ["idea", "validation", "early_stage"],
        "eligible_locations": ["all_india"],
        "mandatory_conditions": ["Must be DPIIT recognized — application cannot proceed without this"],
        "eligibility_criteria": [
            "Startup must be recognized by DPIIT",
            "Must not have received more than Rs 10 lakh of monetary support under other schemes",
        ],
        "funding_amount_min_inr": 2_000_000,
        "funding_amount_max_inr": 5_000_000,
        "is_rolling": True,
    }


# ANIC — no DPIIT mandatory condition, domain-restricted
@pytest.fixture
def anic_opportunity():
    return {
        "_id": "opp_aim-atal-new-india-challenge",
        "title": "Atal New India Challenge (ANIC)",
        "organization": "Atal Innovation Mission",
        "eligible_domains": ["agritech", "edtech", "healthtech", "cleantech", "manufacturing", "other"],
        "eligible_stages": ["early_stage", "growth"],
        "eligible_locations": ["all_india"],
        "mandatory_conditions": [],
        "eligibility_criteria": [
            "Must be a registered Indian startup or MSME",
            "Must have a working prototype or proof of concept",
        ],
        "funding_amount_min_inr": 5_000_000,
        "funding_amount_max_inr": 100_000_000,
        "is_rolling": False,
        "deadline": "2027-03-31",
    }


# ─────────────────────────────────────────────────────────────────
#  EligibilityEvaluationAgent tests
# ─────────────────────────────────────────────────────────────────

class TestEligibilityAgent:

    def test_dpiit_mandatory_pass(self, eligibility_agent, good_startup, sisfs_opportunity):
        """DPIIT-recognized startup should pass the SISFS mandatory condition."""
        result = eligibility_agent.evaluate(good_startup, sisfs_opportunity)
        assert result["mandatory_failed"] == [], (
            f"Should pass mandatory check but got: {result['mandatory_failed']}"
        )

    def test_dpiit_mandatory_fail(self, eligibility_agent, sisfs_opportunity):
        """Non-DPIIT startup must be immediately 'not_eligible' for SISFS."""
        startup = {
            "startup_name": "NoPaper",
            "domain": "fintech",
            "stage": "early_stage",
            "location": {"city": "Delhi", "state": "Delhi"},
            "funding_requirement_inr": 3_000_000,
            "incorporation_status": "registered",   # NOT dpiit_recognized
        }
        result = eligibility_agent.evaluate(startup, sisfs_opportunity)
        assert result["status"] == "not_eligible"
        assert len(result["mandatory_failed"]) > 0
        # Must stop immediately — passed_checks should be 0
        assert result["passed_checks"] == 0

    def test_stage_check_pass(self, eligibility_agent, good_startup, sisfs_opportunity):
        """early_stage startup should pass SISFS stage check."""
        result = eligibility_agent.evaluate(good_startup, sisfs_opportunity)
        stage_detail = next(
            (d for d in result["details"] if d["check"] == "startup_stage"), None
        )
        assert stage_detail is not None
        assert stage_detail["passed"] is True

    def test_stage_check_fail(self, eligibility_agent, sisfs_opportunity):
        """growth-stage startup must fail SISFS stage check (only idea/validation/early_stage allowed)."""
        startup = {
            "startup_name": "GrowFast",
            "domain": "fintech",
            "stage": "growth",
            "location": {"city": "Mumbai", "state": "Maharashtra"},
            "funding_requirement_inr": 3_000_000,
            "incorporation_status": "dpiit_recognized",
        }
        result = eligibility_agent.evaluate(startup, sisfs_opportunity)
        # Either not_eligible (failed check) or stage detail is False
        stage_detail = next(
            (d for d in result["details"] if d["check"] == "startup_stage"), None
        )
        assert stage_detail is not None
        assert stage_detail["passed"] is False

    def test_domain_check_all_domains(self, eligibility_agent, good_startup, sisfs_opportunity):
        """SISFS accepts all domains — any domain should pass domain check."""
        result = eligibility_agent.evaluate(good_startup, sisfs_opportunity)
        domain_detail = next(
            (d for d in result["details"] if d["check"] == "domain"), None
        )
        assert domain_detail is not None
        assert domain_detail["passed"] is True

    def test_domain_check_restricted(self, eligibility_agent, anic_opportunity):
        """ANIC does not list fintech — fintech startup should fail domain check."""
        startup = {
            "startup_name": "PayQuick",
            "domain": "fintech",
            "stage": "early_stage",
            "location": {"city": "Bengaluru", "state": "Karnataka"},
            "funding_requirement_inr": 10_000_000,
            "incorporation_status": "registered",
        }
        result = eligibility_agent.evaluate(startup, anic_opportunity)
        domain_detail = next(
            (d for d in result["details"] if d["check"] == "domain"), None
        )
        assert domain_detail is not None
        assert domain_detail["passed"] is False

    def test_location_all_india(self, eligibility_agent, good_startup, sisfs_opportunity):
        """all_india location flag should pass for any Indian state."""
        result = eligibility_agent.evaluate(good_startup, sisfs_opportunity)
        location_detail = next(
            (d for d in result["details"] if d["check"] == "location"), None
        )
        assert location_detail is not None
        assert location_detail["passed"] is True

    def test_no_mandatory_conditions(self, eligibility_agent, anic_opportunity):
        """ANIC has no mandatory_conditions — mandatory_failed must always be empty."""
        startup = {
            "startup_name": "HealthFirst",
            "domain": "healthtech",
            "stage": "early_stage",
            "location": {"city": "Chennai", "state": "Tamil Nadu"},
            "funding_requirement_inr": 10_000_000,
            "incorporation_status": "registered",
        }
        result = eligibility_agent.evaluate(startup, anic_opportunity)
        assert result["mandatory_failed"] == []

    def test_result_has_all_required_keys(self, eligibility_agent, good_startup, sisfs_opportunity):
        """Result dict must contain all expected keys."""
        result = eligibility_agent.evaluate(good_startup, sisfs_opportunity)
        for key in ("status", "mandatory_failed", "passed_checks", "total_checks",
                    "explanation", "details"):
            assert key in result, f"Missing key: {key}"

    def test_status_values_are_valid(self, eligibility_agent, good_startup, sisfs_opportunity):
        """Status must be one of the four defined values."""
        result = eligibility_agent.evaluate(good_startup, sisfs_opportunity)
        assert result["status"] in (
            "eligible", "possibly_eligible", "not_eligible", "insufficient_info"
        )


# ─────────────────────────────────────────────────────────────────
#  OpportunityMatchingAgent tests
# ─────────────────────────────────────────────────────────────────

class TestMatchingAgent:

    def _make_elig(self, status="eligible", mandatory_failed=None, passed=3, total=4):
        """Helper: create a minimal eligibility result dict."""
        return {
            "status": status,
            "mandatory_failed": mandatory_failed or [],
            "passed_checks": passed,
            "total_checks": total,
            "explanation": "Test result.",
        }

    def test_weights_sum_to_one(self):
        """Scoring weights must sum to exactly 1.0."""
        total = sum(WEIGHTS.values())
        assert abs(total - 1.0) < 1e-9, f"Weights sum to {total}, expected 1.0"

    def test_perfect_match_scores_near_one(self, matching_agent, good_startup, sisfs_opportunity):
        """
        A startup that fully matches domain/stage/location/funding
        should produce an overall_score close to 1.0.
        """
        elig = self._make_elig(status="eligible", passed=4, total=4)
        results = matching_agent.rank(good_startup, [sisfs_opportunity], [elig])
        assert len(results) == 1
        overall = results[0]["scores"]["overall_score"]
        assert overall >= 0.80, f"Expected high score, got {overall}"

    def test_mandatory_fail_zeroes_eligibility_score(
        self, matching_agent, good_startup, sisfs_opportunity
    ):
        """
        When mandatory_failed is non-empty, eligibility_match must be 0.0
        regardless of passed_checks.
        """
        elig = self._make_elig(
            status="not_eligible",
            mandatory_failed=["Must be DPIIT recognized"],
            passed=0, total=4,
        )
        results = matching_agent.rank(good_startup, [sisfs_opportunity], [elig])
        scores = results[0]["scores"]
        assert scores["eligibility_match"] == 0.0, (
            f"Expected eligibility_match=0.0 after mandatory fail, got {scores['eligibility_match']}"
        )

    def test_overall_score_bounded(self, matching_agent, good_startup, sisfs_opportunity):
        """overall_score must always be between 0.0 and 1.0."""
        elig = self._make_elig()
        results = matching_agent.rank(good_startup, [sisfs_opportunity], [elig])
        s = results[0]["scores"]["overall_score"]
        assert 0.0 <= s <= 1.0, f"Score out of bounds: {s}"

    def test_rank_sorts_descending(self, matching_agent, good_startup, sisfs_opportunity, anic_opportunity):
        """
        rank() must return a list sorted by overall_score descending.
        """
        elig_high = self._make_elig(status="eligible", passed=4, total=4)
        elig_low = self._make_elig(status="not_eligible", mandatory_failed=["x"], passed=0, total=4)
        results = matching_agent.rank(
            good_startup,
            [anic_opportunity, sisfs_opportunity],
            [elig_low, elig_high],
        )
        scores = [r["scores"]["overall_score"] for r in results]
        assert scores == sorted(scores, reverse=True), (
            f"Results not sorted descending: {scores}"
        )

    def test_domain_mismatch_zero_domain_score(self, matching_agent, anic_opportunity):
        """
        A fintech startup against an ANIC opportunity (no fintech)
        should get domain_match = 0.0.
        """
        startup = {
            "startup_name": "PayQuick",
            "domain": "fintech",
            "stage": "early_stage",
            "location": {"city": "Pune", "state": "Maharashtra"},
            "funding_requirement_inr": 10_000_000,
            "incorporation_status": "registered",
        }
        elig = self._make_elig(status="not_eligible", passed=1, total=4)
        results = matching_agent.rank(startup, [anic_opportunity], [elig])
        assert results[0]["scores"]["domain_match"] == 0.0

    def test_funding_in_range_scores_one(self, matching_agent, good_startup, sisfs_opportunity):
        """
        good_startup requires 3M INR; SISFS range is 2M–5M.
        funding_range_match must be 1.0.
        """
        elig = self._make_elig()
        results = matching_agent.rank(good_startup, [sisfs_opportunity], [elig])
        assert results[0]["scores"]["funding_range_match"] == 1.0

    def test_result_has_opportunity_fields(self, matching_agent, good_startup, sisfs_opportunity):
        """Each result must contain the expected keys."""
        elig = self._make_elig()
        results = matching_agent.rank(good_startup, [sisfs_opportunity], [elig])
        for key in ("opportunity_id", "opportunity_title", "scores",
                    "eligibility_status", "mandatory_failed", "eligibility_explanation"):
            assert key in results[0], f"Missing key: {key}"

    def test_scores_dict_has_all_components(self, matching_agent, good_startup, sisfs_opportunity):
        """scores dict must contain all 5 component scores plus overall_score."""
        elig = self._make_elig()
        results = matching_agent.rank(good_startup, [sisfs_opportunity], [elig])
        scores = results[0]["scores"]
        for key in ("domain_match", "stage_match", "eligibility_match",
                    "location_match", "funding_range_match", "overall_score"):
            assert key in scores, f"Missing score: {key}"

    def test_empty_opportunities_list(self, matching_agent, good_startup):
        """rank() with empty list must return empty list."""
        results = matching_agent.rank(good_startup, [], [])
        assert results == []
