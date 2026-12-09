"""
FundWise AI — API Integration Tests (Phase 8)
Tests the FastAPI endpoints using TestClient — no real Cloudant/Granite calls
(those services are mocked). Verifies HTTP status codes, response shapes,
auth enforcement, and business logic at the route level.

Run with:
    cd backend
    python -m pytest tests/test_api.py -v

Note: These tests mock Cloudant and Granite so they run offline.
      For live-service tests, run the backend and use test_e2e.py.
"""
import uuid
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import hash_password, create_access_token

client = TestClient(app)

# ─────────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────────

def make_user(uid=None, name="Test User", email="test@example.com"):
    uid = uid or f"usr_{uuid.uuid4().hex}"
    return {
        "_id": uid,
        "name": name,
        "email": email,
        "password_hash": hash_password("password123"),
        "is_active": True,
        "created_at": "2026-01-01T00:00:00+00:00",
    }


def bearer(user_id: str) -> dict:
    """Return Authorization header dict for the given user."""
    token = create_access_token({"sub": user_id})
    return {"Authorization": f"Bearer {token}"}


def make_startup(user_id: str, startup_id: str = None):
    sid = startup_id or f"sp_{uuid.uuid4().hex}"
    return {
        "_id": sid,
        "_rev": "1-abc",
        "type": "startup_profile",
        "user_id": user_id,
        "startup_name": "TestStartup",
        "domain": "fintech",
        "stage": "early_stage",
        "location": {"city": "Pune", "state": "Maharashtra", "country": "India"},
        "funding_requirement_inr": 3000000,
        "business_description": "A fintech startup building digital payment solutions for SMEs in rural India.",
        "team_size": 3,
        "incorporation_status": "dpiit_recognized",
        "dpiit_number": "DIPP12345",
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
    }


def make_opportunity():
    return {
        "_id": "opp_startup-india-seed-fund",
        "type": "funding_opportunity",
        "title": "Startup India Seed Fund Scheme (SISFS)",
        "organization": "Startup India",
        "eligible_domains": ["all"],
        "eligible_stages": ["idea", "validation", "early_stage"],
        "eligible_locations": ["all_india"],
        "mandatory_conditions": ["Must be DPIIT recognized"],
        "eligibility_criteria": ["Must be DPIIT recognized"],
        "funding_amount_min_inr": 2000000,
        "funding_amount_max_inr": 5000000,
        "is_rolling": True,
        "is_active": True,
        "application_url": "https://seedfund.startupindia.gov.in",
        "_rev": "1-xyz",
    }


# ─────────────────────────────────────────────────────────────────
#  Health endpoint
# ─────────────────────────────────────────────────────────────────

class TestHealth:

    def test_health_ok(self):
        """GET /api/v1/health must return 200."""
        resp = client.get("/api/v1/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] in ("ok", "degraded", "error")

    def test_root_ok(self):
        """GET / must return 200 with an API running message."""
        resp = client.get("/")
        assert resp.status_code == 200
        assert "FundWise" in resp.json()["message"]


# ─────────────────────────────────────────────────────────────────
#  Auth endpoints
# ─────────────────────────────────────────────────────────────────

class TestAuthRegister:

    def test_register_success(self):
        """POST /auth/register with valid data → 201 + user object."""
        with patch("app.api.routes.auth.cloudant_service") as mock_cs:
            mock_cs.query_by_field.return_value = []  # no existing user
            mock_cs.create_document.return_value = make_user(email="new@example.com")

            resp = client.post("/api/v1/auth/register", json={
                "name": "New User",
                "email": "new@example.com",
                "password": "securePass1",
            })

        assert resp.status_code == 201, resp.text
        data = resp.json()
        assert data["email"] == "new@example.com"
        assert "id" in data
        assert "password_hash" not in data  # must never be returned

    def test_register_duplicate_email(self):
        """Registering with an existing email → 409 Conflict."""
        existing = make_user()
        with patch("app.api.routes.auth.cloudant_service") as mock_cs:
            mock_cs.query_by_field.return_value = [existing]

            resp = client.post("/api/v1/auth/register", json={
                "name": "Dup User",
                "email": existing["email"],
                "password": "securePass1",
            })

        assert resp.status_code == 409

    def test_register_short_password(self):
        """Password shorter than 8 characters → 422 Unprocessable Entity."""
        resp = client.post("/api/v1/auth/register", json={
            "name": "Bad User",
            "email": "bad@example.com",
            "password": "short",
        })
        assert resp.status_code == 422

    def test_register_invalid_email(self):
        """Invalid email format → 422."""
        resp = client.post("/api/v1/auth/register", json={
            "name": "Bad User",
            "email": "not-an-email",
            "password": "securePass1",
        })
        assert resp.status_code == 422


class TestAuthLogin:

    def test_login_success(self):
        """POST /auth/login with valid credentials → 200 + access_token."""
        user = make_user()
        with patch("app.api.routes.auth.cloudant_service") as mock_cs:
            mock_cs.query_by_field.return_value = [user]

            resp = client.post("/api/v1/auth/login", json={
                "email": user["email"],
                "password": "password123",
            })

        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] > 0

    def test_login_wrong_password(self):
        """Wrong password → 401 Unauthorized."""
        user = make_user()
        with patch("app.api.routes.auth.cloudant_service") as mock_cs:
            mock_cs.query_by_field.return_value = [user]

            resp = client.post("/api/v1/auth/login", json={
                "email": user["email"],
                "password": "wrongpassword",
            })

        assert resp.status_code == 401

    def test_login_nonexistent_user(self):
        """Login with an email that doesn't exist → 401."""
        with patch("app.api.routes.auth.cloudant_service") as mock_cs:
            mock_cs.query_by_field.return_value = []

            resp = client.post("/api/v1/auth/login", json={
                "email": "ghost@example.com",
                "password": "password123",
            })

        assert resp.status_code == 401

    def test_get_me_requires_auth(self):
        """GET /auth/me without token → 401."""
        resp = client.get("/api/v1/auth/me")
        assert resp.status_code == 401

    def test_get_me_with_valid_token(self):
        """GET /auth/me with valid token → 200 + user object."""
        user = make_user()
        with patch("app.api.dependencies.cloudant_service") as mock_cs:
            mock_cs.get_document.return_value = user

            resp = client.get("/api/v1/auth/me", headers=bearer(user["_id"]))

        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == user["email"]


# ─────────────────────────────────────────────────────────────────
#  Startup Profile endpoints
# ─────────────────────────────────────────────────────────────────

class TestStartupProfile:

    VALID_PROFILE = {
        "startup_name": "FundWise Test",
        "domain": "fintech",
        "stage": "early_stage",
        "location": {"city": "Pune", "state": "Maharashtra", "country": "India"},
        "funding_requirement_inr": 3000000,
        "business_description": "A fintech startup building digital payment solutions for SMEs in rural India.",
        "team_size": 3,
        "incorporation_status": "dpiit_recognized",
        "dpiit_number": "DIPP12345",
    }

    def test_create_profile_requires_auth(self):
        """POST /startups/profile without token → 401."""
        resp = client.post("/api/v1/startups/profile", json=self.VALID_PROFILE)
        assert resp.status_code == 401

    def test_create_profile_success(self):
        """POST /startups/profile with valid data → 201."""
        user = make_user()
        profile = make_startup(user["_id"])

        with patch("app.api.routes.startups.cloudant_service") as mock_cs, \
             patch("app.api.dependencies.cloudant_service") as mock_dep:

            mock_dep.get_document.return_value = user
            mock_cs.query_by_field.return_value = []  # no existing profile
            mock_cs.create_document.return_value = profile

            resp = client.post(
                "/api/v1/startups/profile",
                json=self.VALID_PROFILE,
                headers=bearer(user["_id"]),
            )

        assert resp.status_code == 201, resp.text
        data = resp.json()
        assert data["startup_name"] == profile["startup_name"]

    def test_create_profile_duplicate(self):
        """Creating a second profile for the same user → 409 Conflict."""
        user = make_user()
        existing_profile = make_startup(user["_id"])

        with patch("app.api.routes.startups.cloudant_service") as mock_cs, \
             patch("app.api.dependencies.cloudant_service") as mock_dep:

            mock_dep.get_document.return_value = user
            mock_cs.query_by_field.return_value = [existing_profile]

            resp = client.post(
                "/api/v1/startups/profile",
                json=self.VALID_PROFILE,
                headers=bearer(user["_id"]),
            )

        assert resp.status_code == 409

    def test_get_profile_success(self):
        """GET /startups/profile with valid token → 200."""
        user = make_user()
        profile = make_startup(user["_id"])

        with patch("app.api.routes.startups.cloudant_service") as mock_cs, \
             patch("app.api.dependencies.cloudant_service") as mock_dep:

            mock_dep.get_document.return_value = user
            mock_cs.query_by_field.return_value = [profile]

            resp = client.get("/api/v1/startups/profile", headers=bearer(user["_id"]))

        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == user["_id"]

    def test_get_profile_not_found(self):
        """GET /startups/profile when no profile exists → 404."""
        user = make_user()

        with patch("app.api.routes.startups.cloudant_service") as mock_cs, \
             patch("app.api.dependencies.cloudant_service") as mock_dep:

            mock_dep.get_document.return_value = user
            mock_cs.query_by_field.return_value = []

            resp = client.get("/api/v1/startups/profile", headers=bearer(user["_id"]))

        assert resp.status_code == 404

    def test_invalid_domain_rejected(self):
        """Profile with invalid domain enum value → 422."""
        user = make_user()
        bad_profile = {**self.VALID_PROFILE, "domain": "blockchain"}  # not in DomainEnum

        with patch("app.api.dependencies.cloudant_service") as mock_dep:
            mock_dep.get_document.return_value = user

            resp = client.post(
                "/api/v1/startups/profile",
                json=bad_profile,
                headers=bearer(user["_id"]),
            )

        assert resp.status_code == 422

    def test_invalid_stage_rejected(self):
        """Profile with invalid stage enum value → 422."""
        user = make_user()
        bad_profile = {**self.VALID_PROFILE, "stage": "unicorn"}  # not in StageEnum

        with patch("app.api.dependencies.cloudant_service") as mock_dep:
            mock_dep.get_document.return_value = user

            resp = client.post(
                "/api/v1/startups/profile",
                json=bad_profile,
                headers=bearer(user["_id"]),
            )

        assert resp.status_code == 422


# ─────────────────────────────────────────────────────────────────
#  Opportunities endpoints
# ─────────────────────────────────────────────────────────────────

class TestOpportunities:

    def test_list_opportunities(self):
        """GET /opportunities returns a list."""
        opp = make_opportunity()
        with patch("app.api.routes.opportunities.cloudant_service") as mock_cs:
            mock_cs.get_all_documents.return_value = [opp]

            resp = client.get("/api/v1/opportunities")

        assert resp.status_code == 200
        data = resp.json()
        assert "results" in data
        assert data["total"] == 1
        assert data["results"][0]["_id"] == opp["_id"]
        # _rev must not be leaked to client
        assert "_rev" not in data["results"][0]

    def test_list_opportunities_domain_filter(self):
        """GET /opportunities?domain=healthtech returns only healthtech schemes."""
        fintech_opp = {**make_opportunity(), "_id": "opp_fintech", "eligible_domains": ["fintech"]}
        health_opp = {**make_opportunity(), "_id": "opp_health", "eligible_domains": ["healthtech"]}

        with patch("app.api.routes.opportunities.cloudant_service") as mock_cs:
            mock_cs.get_all_documents.return_value = [fintech_opp, health_opp]

            resp = client.get("/api/v1/opportunities?domain=healthtech")

        assert resp.status_code == 200
        data = resp.json()
        assert all(
            "healthtech" in r["eligible_domains"] or "all" in r["eligible_domains"]
            for r in data["results"]
        )

    def test_get_opportunity_by_id(self):
        """GET /opportunities/{id} returns single opportunity."""
        opp = make_opportunity()
        with patch("app.api.routes.opportunities.cloudant_service") as mock_cs:
            mock_cs.get_document.return_value = opp

            resp = client.get(f"/api/v1/opportunities/{opp['_id']}")

        assert resp.status_code == 200
        assert resp.json()["_id"] == opp["_id"]

    def test_get_opportunity_not_found(self):
        """GET /opportunities/{id} for missing ID → 404."""
        with patch("app.api.routes.opportunities.cloudant_service") as mock_cs:
            mock_cs.get_document.return_value = None

            resp = client.get("/api/v1/opportunities/nonexistent_id")

        assert resp.status_code == 404


# ─────────────────────────────────────────────────────────────────
#  Matching endpoints
# ─────────────────────────────────────────────────────────────────

class TestMatching:

    def test_run_matching_requires_auth(self):
        """POST /matching/run without token → 401."""
        resp = client.post("/api/v1/matching/run")
        assert resp.status_code == 401

    def test_get_results_requires_auth(self):
        """GET /matching/results without token → 401."""
        resp = client.get("/api/v1/matching/results")
        assert resp.status_code == 401

    def test_get_results_empty(self):
        """GET /matching/results when no results cached → 200 with empty list."""
        user = make_user()
        with patch("app.api.routes.matching.cloudant_service") as mock_cs, \
             patch("app.api.dependencies.cloudant_service") as mock_dep:

            mock_dep.get_document.return_value = user
            mock_cs.ensure_database_exists.return_value = None
            mock_cs.query_by_field.return_value = []

            resp = client.get("/api/v1/matching/results", headers=bearer(user["_id"]))

        assert resp.status_code == 200
        data = resp.json()
        assert data["matched"] == []

    def test_compare_requires_at_least_two(self):
        """GET /matching/compare with only one ID → 400 Bad Request."""
        user = make_user()
        with patch("app.api.dependencies.cloudant_service") as mock_dep:
            mock_dep.get_document.return_value = user

            resp = client.get(
                "/api/v1/matching/compare?ids=opp_startup-india-seed-fund",
                headers=bearer(user["_id"]),
            )

        assert resp.status_code == 400

    def test_compare_too_many(self):
        """GET /matching/compare with 5 IDs → 400 Bad Request."""
        user = make_user()
        ids = ",".join([f"opp_{i}" for i in range(5)])
        with patch("app.api.dependencies.cloudant_service") as mock_dep:
            mock_dep.get_document.return_value = user

            resp = client.get(
                f"/api/v1/matching/compare?ids={ids}",
                headers=bearer(user["_id"]),
            )

        assert resp.status_code == 400


# ─────────────────────────────────────────────────────────────────
#  Proposals endpoints
# ─────────────────────────────────────────────────────────────────

class TestProposals:

    def test_ask_requires_auth(self):
        """POST /proposals/ask without token → 401."""
        resp = client.post("/api/v1/proposals/ask", json={"question": "What is SISFS?"})
        assert resp.status_code == 401

    def test_list_proposals_requires_auth(self):
        """GET /proposals without token → 401."""
        resp = client.get("/api/v1/proposals")
        assert resp.status_code == 401

    def test_list_proposals_empty(self):
        """GET /proposals when user has none → 200 with empty list."""
        user = make_user()
        with patch("app.api.routes.proposals.cloudant_service") as mock_cs, \
             patch("app.api.dependencies.cloudant_service") as mock_dep:

            mock_dep.get_document.return_value = user
            mock_cs.ensure_database_exists.return_value = None
            mock_cs.query_by_field.return_value = []

            resp = client.get("/api/v1/proposals", headers=bearer(user["_id"]))

        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["proposals"] == []

    def test_get_proposal_not_found(self):
        """GET /proposals/nonexistent → 404."""
        user = make_user()
        with patch("app.api.routes.proposals.cloudant_service") as mock_cs, \
             patch("app.api.dependencies.cloudant_service") as mock_dep:

            mock_dep.get_document.return_value = user
            mock_cs.get_document.return_value = None  # not found

            resp = client.get("/api/v1/proposals/nonexistent", headers=bearer(user["_id"]))

        assert resp.status_code == 404

    def test_get_proposal_wrong_user(self):
        """GET /proposals/{id} for another user's proposal → 404 (not 403, to avoid leaking existence)."""
        user = make_user()
        other_user_id = f"usr_{uuid.uuid4().hex}"
        proposal = {
            "_id": "app_abc",
            "user_id": other_user_id,  # belongs to a different user
            "proposal_content": {},
        }
        with patch("app.api.routes.proposals.cloudant_service") as mock_cs, \
             patch("app.api.dependencies.cloudant_service") as mock_dep:

            mock_dep.get_document.return_value = user
            mock_cs.get_document.return_value = proposal

            resp = client.get("/api/v1/proposals/app_abc", headers=bearer(user["_id"]))

        assert resp.status_code == 404
