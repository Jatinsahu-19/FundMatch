# FundWise AI — API Design

## Overview

**Base URL (development):** `http://localhost:8000/api/v1`

All endpoints return JSON. Authenticated endpoints require a Bearer JWT token in the `Authorization` header:

```
Authorization: Bearer <your_jwt_token>
```

Tokens are obtained from `POST /auth/login`.

---

## Authentication (`/auth`)

### `POST /auth/register`
Create a new user account.

**Request body:**
```json
{
  "name": "Jatin Sahu",
  "email": "jatin@example.com",
  "password": "strongpassword123"
}
```

**Response `201`:**
```json
{
  "id": "usr_abc123",
  "name": "Jatin Sahu",
  "email": "jatin@example.com",
  "is_active": true,
  "created_at": "2026-01-15T10:30:00Z"
}
```

---

### `POST /auth/login`
Login and receive a JWT token.

**Request body:**
```json
{
  "email": "jatin@example.com",
  "password": "strongpassword123"
}
```

**Response `200`:**
```json
{
  "access_token": "<jwt_token>",
  "token_type": "bearer",
  "expires_in": 3600
}
```

---

### `GET /auth/me`
Get the currently authenticated user. Requires token.

**Response `200`:** Same as `UserResponse` above.

---

## Startup Profile (`/startups`)

### `POST /startups/profile`
Create the user's startup profile. One per user.

**Request body:**
```json
{
  "startup_name": "HealthBridge",
  "domain": "healthtech",
  "stage": "early_stage",
  "location": { "city": "Pune", "state": "Maharashtra", "country": "India" },
  "funding_requirement_inr": 5000000,
  "business_description": "AI-powered rural health diagnostics platform...",
  "team_size": 4,
  "incorporation_status": "dpiit_recognized",
  "dpiit_number": "DIPP12345"
}
```

**Response `201`:** Full `StartupProfileResponse`.

---

### `GET /startups/profile`
Get the authenticated user's startup profile.

**Response `200`:** `StartupProfileResponse`.

---

### `PUT /startups/profile`
Update the authenticated user's startup profile. Accepts partial updates.

**Response `200`:** Updated `StartupProfileResponse`.

---

## Funding Opportunities (`/opportunities`)

### `GET /opportunities`
List all active funding opportunities. No authentication required.

**Query parameters:**
- `page` (int, default 1)
- `limit` (int, default 20, max 50)
- `domain` (string, optional) — filter by domain
- `stage` (string, optional) — filter by startup stage

**Response `200`:**
```json
{
  "total": 6,
  "page": 1,
  "results": [ ... array of OpportunityResponse ... ]
}
```

---

### `GET /opportunities/{id}`
Get full details of a single opportunity.

**Response `200`:** `OpportunityResponse`.

---

### `GET /opportunities/search`
Search opportunities by keyword.

**Query parameters:**
- `q` (string, required) — search query

**Response `200`:** Same structure as `GET /opportunities`.

---

### `GET /opportunities/deadlines`
Get upcoming deadlines sorted by date (soonest first). Excludes rolling schemes.

**Response `200`:**
```json
[
  {
    "opportunity_id": "opp_tdb-startup-grant",
    "title": "TDB Startup Grant",
    "deadline": "2027-03-31",
    "days_remaining": 117
  }
]
```

---

## Matching (`/matching`)

### `POST /matching/run`
Run the full matching pipeline for the authenticated user's startup profile. Calls the AgentOrchestrator.

**Request body:** Empty `{}` — uses the user's saved profile.

**Response `200`:**
```json
{
  "startup_id": "sp_xyz",
  "total_opportunities": 6,
  "matched": [ ... array of MatchingResultResponse sorted by overall_score desc ... ]
}
```

---

### `GET /matching/results`
Get the most recent cached matching results (from the last `POST /matching/run`).

**Response `200`:** Same as above.

---

### `GET /matching/compare`
Compare two or more opportunities side by side.

**Query parameters:**
- `ids` (comma-separated string) — e.g. `?ids=opp_sisfs,opp_tdb-startup-grant`

**Response `200`:**
```json
{
  "comparison": [
    {
      "opportunity_id": "opp_sisfs",
      "title": "...",
      "funding_amount_max_inr": 5000000,
      "eligibility_status": "eligible",
      "overall_score": 0.88,
      "deadline": null,
      "is_rolling": true
    }
  ]
}
```

---

## Proposals (`/proposals`)

### `POST /proposals/generate`
Generate a proposal draft using IBM Granite. Calls ProposalGenerationAgent.

**Request body:**
```json
{
  "startup_id": "sp_xyz",
  "opportunity_id": "opp_sisfs"
}
```

**Response `201`:** `ApplicationResponse` with `status: "draft"` and a prominent warning that content requires human review.

---

### `GET /proposals`
List all proposal drafts for the authenticated user.

**Response `200`:** Array of `ApplicationResponse`.

---

### `GET /proposals/{id}`
Get a single proposal draft.

**Response `200`:** `ApplicationResponse`.

---

### `PUT /proposals/{id}`
Save human-edited proposal content and mark as reviewed.

**Request body:**
```json
{
  "proposal_content": { ... },
  "generation_metadata": { "human_reviewed": true, "review_notes": "Edited problem statement" }
}
```

**Response `200`:** Updated `ApplicationResponse` with `status: "reviewed"`.

---

## Saved Opportunities (`/saved`)

### `POST /saved/{opportunity_id}`
Save an opportunity for later.

**Response `201`:**
```json
{ "saved": true, "opportunity_id": "opp_sisfs", "saved_at": "2026-01-15T10:30:00Z" }
```

---

### `DELETE /saved/{opportunity_id}`
Remove a saved opportunity.

**Response `200`:**
```json
{ "removed": true }
```

---

### `GET /saved`
List all saved opportunities for the authenticated user.

**Response `200`:** Array of `{ saved_opportunity fields + OpportunityResponse }`.

---

## Documents (`/documents`)

### `POST /documents/upload`
Upload a PDF (business plan, project report, etc.) to IBM Cloud Object Storage.

**Request:** `multipart/form-data` with field `file`.

**Response `201`:**
```json
{
  "document_id": "doc_abc123",
  "filename": "business_plan.pdf",
  "size_bytes": 204800,
  "uploaded_at": "2026-01-15T10:30:00Z"
}
```

---

## System (`/health`)

### `GET /health`
Basic health check — always returns 200 if the backend is running.

**Response `200`:**
```json
{ "status": "ok", "version": "0.1.0" }
```

---

### `GET /health/services`
Check connectivity to all IBM Cloud services.

**Response `200`:**
```json
{
  "watsonx_ai": "connected",
  "cloudant": "connected",
  "object_storage": "connected",
  "chromadb": "ready"
}
```

---

## Error Response Format

All errors follow this structure:

```json
{
  "detail": "Human-readable error message",
  "code": "ERROR_CODE",
  "status": 400
}
```

Common status codes:
- `400` — Bad request / validation error
- `401` — Not authenticated
- `403` — Not authorized
- `404` — Resource not found
- `422` — Pydantic validation failed (FastAPI default)
- `500` — Internal server error
