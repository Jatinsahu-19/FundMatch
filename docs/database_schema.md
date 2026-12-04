# FundWise AI — Database Schema

## Database: IBM Cloudant (NoSQL Document Store)

Cloudant is a JSON document database — not a relational database. Key differences to understand:

- There are no tables. Instead there are **databases** (also called collections).
- Every document has a system-managed `_id` and `_rev` field.
- There are no foreign keys. Documents reference each other by storing the `_id` of the related document.
- Queries use **design documents** with MapReduce views for indexed lookups.
- Cross-collection joins happen at the **application layer** in Python, not in the database.

## Naming Convention

All database names use the prefix defined by `CLOUDANT_DB_PREFIX` in `.env` (default: `fundwise`).

| Collection | Full Database Name |
|---|---|
| users | `fundwise_users` |
| startup_profiles | `fundwise_startup_profiles` |
| funding_opportunities | `fundwise_funding_opportunities` |
| saved_opportunities | `fundwise_saved_opportunities` |
| applications | `fundwise_applications` |
| matching_results | `fundwise_matching_results` |

---

## Collection: `fundwise_users`

Stores registered user accounts.

```json
{
  "_id": "usr_<uuid4>",
  "type": "user",
  "name": "string",
  "email": "string — unique, lowercase",
  "password_hash": "string — bcrypt hash, never store plain text",
  "is_active": true,
  "created_at": "2026-01-15T10:30:00Z"
}
```

**Indexes required:**
- View on `email` → used for login lookup (must be unique)

---

## Collection: `fundwise_startup_profiles`

One profile per user. A user may update their profile but only one active profile exists per user.

```json
{
  "_id": "sp_<uuid4>",
  "type": "startup_profile",
  "user_id": "usr_<uuid4>",
  "startup_name": "string",
  "domain": "agritech | edtech | healthtech | fintech | cleantech | manufacturing | other",
  "stage": "idea | validation | early_stage | growth | scale",
  "location": {
    "city": "string",
    "state": "string",
    "country": "India"
  },
  "funding_requirement_inr": 5000000,
  "business_description": "string — max 2000 characters",
  "team_size": 4,
  "incorporation_status": "not_incorporated | registered | dpiit_recognized",
  "dpiit_number": "string | null",
  "created_at": "2026-01-15T10:30:00Z",
  "updated_at": "2026-01-15T10:30:00Z"
}
```

**Indexes required:**
- View on `user_id` → fetch a user's profile by their user ID

---

## Collection: `fundwise_funding_opportunities`

The verified funding opportunity dataset. Populated from the hand-curated JSON file and loaded into Cloudant during Phase 4.

```json
{
  "_id": "opp_startup-india-seed-fund",
  "type": "funding_opportunity",
  "title": "Startup India Seed Fund Scheme",
  "organization": "Startup India",
  "ministry": "Department for Promotion of Industry and Internal Trade (DPIIT)",
  "funding_amount_min_inr": 2000000,
  "funding_amount_max_inr": 5000000,
  "funding_type": "grant | equity | loan | prize | incubation",
  "eligible_domains": ["all"],
  "eligible_stages": ["idea", "validation", "early_stage"],
  "eligible_locations": ["all_india"],
  "eligibility_criteria": [
    "Startup must be recognized by DPIIT",
    "Startup should not have received more than Rs 10 lakh in funding"
  ],
  "mandatory_conditions": [
    "Must be DPIIT recognized"
  ],
  "required_documents": [
    "DPIIT recognition certificate",
    "Business plan",
    "Team details"
  ],
  "deadline": null,
  "is_rolling": true,
  "application_url": "https://seedfund.startupindia.gov.in",
  "official_source_url": "https://seedfund.startupindia.gov.in",
  "last_verified": "2026-12-01",
  "verified_by": "Jatin Sahu",
  "is_active": true,
  "tags": ["seed funding", "dpiit", "early stage", "all domains"],
  "created_at": "2026-12-01T00:00:00Z"
}
```

**Indexes required:**
- View on `is_active` + `deadline` → fetch active, non-expired opportunities
- View on `eligible_domains` → filter by domain
- View on `eligible_stages` → filter by startup stage

---

## Collection: `fundwise_saved_opportunities`

Tracks which opportunities a user has bookmarked.

```json
{
  "_id": "saved_<uuid4>",
  "type": "saved_opportunity",
  "user_id": "usr_<uuid4>",
  "opportunity_id": "opp_startup-india-seed-fund",
  "saved_at": "2026-01-15T10:30:00Z",
  "notes": "string | null"
}
```

**Indexes required:**
- View on `user_id` → fetch all saved opportunities for a user

---

## Collection: `fundwise_applications`

Stores AI-generated proposal drafts. Each document represents one draft for one opportunity.

```json
{
  "_id": "app_<uuid4>",
  "type": "application",
  "user_id": "usr_<uuid4>",
  "startup_id": "sp_<uuid4>",
  "opportunity_id": "opp_startup-india-seed-fund",
  "proposal_content": {
    "startup_summary": "string",
    "problem_statement": "string",
    "proposed_solution": "string",
    "project_description": "string",
    "funding_justification": "string"
  },
  "generation_metadata": {
    "model_used": "ibm/granite-13b-instruct-v2",
    "generated_at": "2026-01-15T10:30:00Z",
    "human_reviewed": false,
    "review_notes": null
  },
  "status": "draft | reviewed | submitted | rejected",
  "created_at": "2026-01-15T10:30:00Z",
  "updated_at": "2026-01-15T10:30:00Z"
}
```

**Indexes required:**
- View on `user_id` → fetch all drafts for a user
- View on `user_id` + `opportunity_id` → check if draft exists for a specific opportunity

---

## Collection: `fundwise_matching_results`

Caches the most recent matching run results for a startup profile.

```json
{
  "_id": "match_<uuid4>",
  "type": "matching_result",
  "user_id": "usr_<uuid4>",
  "startup_id": "sp_<uuid4>",
  "opportunity_id": "opp_startup-india-seed-fund",
  "scores": {
    "domain_match": 0.9,
    "stage_match": 1.0,
    "eligibility_match": 0.8,
    "location_match": 1.0,
    "funding_range_match": 0.7,
    "overall_score": 0.88
  },
  "eligibility_status": "eligible | possibly_eligible | not_eligible | insufficient_info",
  "mandatory_failed": [],
  "explanation": "Your healthtech startup in the early_stage matches this scheme's domain and stage requirements. DPIIT recognition is required — please verify your status.",
  "computed_at": "2026-01-15T10:30:00Z"
}
```

**Indexes required:**
- View on `startup_id` → fetch all match results for a profile
- View on `startup_id` + `overall_score` (descending) → ranked results

---

## Scoring Weights Reference

| Factor | Weight | How Computed |
|---|---|---|
| Domain match | 25% | Exact or wildcard match against `eligible_domains` |
| Startup stage | 25% | Exact match against `eligible_stages` |
| Eligibility match | 30% | Ratio of passed conditions to total conditions |
| Location match | 10% | State match or `all_india` flag |
| Funding range match | 10% | Startup requirement within scheme's min–max range |

> **Rule:** If any item in `mandatory_conditions` fails, `eligibility_status` is set to `not_eligible` regardless of the overall score. The score is still calculated and displayed, but the mandatory failure is prominently shown.

---

## What ChromaDB Stores (Separate from Cloudant)

ChromaDB is NOT used for the main data — that lives in Cloudant. ChromaDB stores only:

| Collection | Content |
|---|---|
| `opportunities` | Text embeddings of each funding opportunity's title + description + eligibility criteria. Used for semantic similarity search during RAG. |

Each ChromaDB document has:
- `id`: the same `opportunity_id` as in Cloudant
- `embedding`: float vector (dimension depends on embedding model)
- `metadata`: `{ opportunity_id, title, domain, stage, deadline, source_url }`
- `document`: the raw text that was embedded
