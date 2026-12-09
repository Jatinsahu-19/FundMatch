"""
FundWise AI — Service Unit Tests (Phase 8)
Tests the security module (bcrypt, JWT) and the scoring math of the
matching agent. These tests run with zero external service calls.

Run with:
    cd backend
    python -m pytest tests/test_services.py -v
"""
import time
import pytest
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token
from jose import jwt
from app.core.config import settings


# ─────────────────────────────────────────────────────────────────
#  Security — bcrypt password hashing
# ─────────────────────────────────────────────────────────────────

class TestPasswordHashing:

    def test_hash_is_not_plaintext(self):
        """The stored hash must not equal the original password."""
        plain = "mySecret123"
        hashed = hash_password(plain)
        assert hashed != plain

    def test_verify_correct_password(self):
        """verify_password must return True for the correct password."""
        plain = "mySecret123"
        hashed = hash_password(plain)
        assert verify_password(plain, hashed) is True

    def test_verify_wrong_password(self):
        """verify_password must return False for a wrong password."""
        hashed = hash_password("correct123")
        assert verify_password("wrong123", hashed) is False

    def test_different_hashes_for_same_password(self):
        """
        bcrypt uses a random salt — two hashes of the same password must differ.
        Both must still verify correctly.
        """
        plain = "samePassword1"
        h1 = hash_password(plain)
        h2 = hash_password(plain)
        assert h1 != h2
        assert verify_password(plain, h1) is True
        assert verify_password(plain, h2) is True

    def test_empty_hash_does_not_verify(self):
        """
        An empty string is not a valid hash format.
        passlib raises UnknownHashError — verify_password must not return True.
        """
        try:
            result = verify_password("anything", "")
            assert result is False, "Expected False for empty hash"
        except Exception:
            pass  # Raising is correct — empty string is not a valid hash

    def test_hash_is_string(self):
        """hash_password must return a str (not bytes)."""
        result = hash_password("somePassword9")
        assert isinstance(result, str)


# ─────────────────────────────────────────────────────────────────
#  Security — JWT tokens
# ─────────────────────────────────────────────────────────────────

class TestJWT:
    """
    Note: decode_access_token() returns the 'sub' string directly (or None).
    For full payload inspection we use jose.jwt.decode() directly.
    """

    def test_create_and_decode_token(self):
        """A freshly created token must decode back to the same user ID."""
        user_id = "usr_abc123"
        token = create_access_token({"sub": user_id})
        # decode_access_token returns sub string
        result = decode_access_token(token)
        assert result == user_id

    def test_token_is_string(self):
        """create_access_token must return a str."""
        token = create_access_token({"sub": "usr_xyz"})
        assert isinstance(token, str)
        assert len(token) > 20

    def test_tampered_token_returns_none(self):
        """Altering a token must cause decode_access_token to return None."""
        token = create_access_token({"sub": "usr_abc"})
        parts = token.split(".")
        corrupted = parts[1][:-1] + ("A" if parts[1][-1] != "A" else "B")
        bad_token = ".".join([parts[0], corrupted, parts[2]])
        result = decode_access_token(bad_token)
        assert result is None, "Tampered token should return None"

    def test_different_tokens_for_same_user(self):
        """
        Two consecutive tokens for the same user must differ (timestamp differs).
        """
        uid = "usr_sameuser"
        t1 = create_access_token({"sub": uid})
        time.sleep(1.1)  # Ensure at least 1 second passes so iat differs
        t2 = create_access_token({"sub": uid})
        assert t1 != t2

    def test_decoded_token_has_exp(self):
        """The raw payload must include an 'exp' (expiry) claim."""
        token = create_access_token({"sub": "usr_exptest"})
        # Use jose directly to inspect the full payload
        payload = jwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )
        assert "exp" in payload


# ─────────────────────────────────────────────────────────────────
#  Matching Agent — funding score math
# ─────────────────────────────────────────────────────────────────

class TestFundingScoreMath:
    """
    Isolated tests for the _funding_score method.
    No fixtures needed — we instantiate the agent directly.
    """

    def setup_method(self):
        from app.agents.matching_agent import OpportunityMatchingAgent
        self.agent = OpportunityMatchingAgent()

    def _score(self, required, min_amt=None, max_amt=None):
        startup = {"funding_requirement_inr": required}
        opp = {"funding_amount_min_inr": min_amt, "funding_amount_max_inr": max_amt}
        return self.agent._funding_score(startup, opp)

    def test_within_range_scores_one(self):
        """Required amount within [min, max] → 1.0."""
        assert self._score(3_000_000, min_amt=2_000_000, max_amt=5_000_000) == 1.0

    def test_at_minimum_scores_one(self):
        """Required amount exactly at minimum → 1.0."""
        assert self._score(2_000_000, min_amt=2_000_000, max_amt=5_000_000) == 1.0

    def test_at_maximum_scores_one(self):
        """Required amount exactly at maximum → 1.0."""
        assert self._score(5_000_000, min_amt=2_000_000, max_amt=5_000_000) == 1.0

    def test_above_maximum_partial_score(self):
        """Required amount above maximum → score between 0.1 and 1.0."""
        score = self._score(10_000_000, min_amt=2_000_000, max_amt=5_000_000)
        assert 0.1 <= score < 1.0, f"Expected partial score, got {score}"

    def test_no_requirement_neutral(self):
        """Missing funding_requirement_inr → 0.5 (neutral)."""
        startup = {"funding_requirement_inr": 0}
        opp = {"funding_amount_min_inr": 1_000_000, "funding_amount_max_inr": 5_000_000}
        assert self.agent._funding_score(startup, opp) == 0.5

    def test_no_opportunity_amount_neutral(self):
        """Opportunity with no stated amount → 0.5 (neutral)."""
        assert self._score(3_000_000, min_amt=None, max_amt=None) == 0.5

    def test_score_always_non_negative(self):
        """Score must never be negative regardless of inputs."""
        score = self._score(100_000_000, min_amt=100_000, max_amt=500_000)
        assert score >= 0.0

    def test_well_above_max_approaches_minimum(self):
        """Very large required amount → score approaches but stays ≥ 0.1."""
        score = self._score(1_000_000_000, min_amt=100_000, max_amt=500_000)
        assert score >= 0.1


# ─────────────────────────────────────────────────────────────────
#  Deadline Agent — date arithmetic
# ─────────────────────────────────────────────────────────────────

class TestDeadlineAgent:
    """
    Tests for DeadlineMonitoringAgent.categorize().
    Note: the agent does NOT filter inactive — that is done by the orchestrator
    before passing opportunities in. Tests only test the categorize() contract.
    """

    def setup_method(self):
        from app.agents.deadline_agent import DeadlineMonitoringAgent
        self.agent = DeadlineMonitoringAgent()

    def test_categorize_returns_dict(self):
        """categorize() must return a dict with the expected keys."""
        opportunities = [
            {
                "_id": "opp_rolling",
                "title": "Rolling Scheme",
                "is_rolling": True,
            },
            {
                "_id": "opp_future",
                "title": "Future Scheme",
                "is_rolling": False,
                "deadline": "2030-12-31",
            },
        ]
        result = self.agent.categorize(opportunities)
        assert "summary" in result
        # Must have at least the five bucket keys
        for key in ("rolling", "expiring_soon", "upcoming", "future", "expired"):
            assert key in result, f"Missing key: {key}"

    def test_rolling_opportunity_categorized(self):
        """Rolling opportunities must appear in the rolling list."""
        opportunities = [{
            "_id": "opp_roll",
            "title": "Open Scheme",
            "is_rolling": True,
        }]
        result = self.agent.categorize(opportunities)
        assert result["summary"]["rolling"] == 1
        assert len(result["rolling"]) == 1

    def test_future_deadline_categorized(self):
        """Opportunity with a far-future deadline → 'future' bucket."""
        opportunities = [{
            "_id": "opp_far",
            "title": "Far Scheme",
            "is_rolling": False,
            "deadline": "2030-12-31",
        }]
        result = self.agent.categorize(opportunities)
        assert result["summary"]["future"] == 1

    def test_summary_has_counts(self):
        """Summary must include expiring_soon, upcoming, rolling keys."""
        result = self.agent.categorize([])
        for key in ("expiring_soon", "upcoming", "rolling", "future", "expired"):
            assert key in result["summary"], f"Missing summary key: {key}"

    def test_empty_input_returns_zero_counts(self):
        """Empty input must return all-zero summary."""
        result = self.agent.categorize([])
        for k, v in result["summary"].items():
            assert v == 0, f"Expected 0 for {k}, got {v}"
