# FundWise AI – Phase 1 Architecture and Planning Document

## Top-Level Overview

**Goal:** Build an agentic AI-powered funding finder for Indian startups that uses IBM Granite (via watsonx.ai) and a RAG pipeline to discover, evaluate, rank, and help draft proposals for government grants and funding schemes.

**Scope of this document:** Complete Phase 1 — Architecture, Database Schema, API Design, Agent Workflow, IBM Cloud service selection, and phased implementation roadmap. No application code is generated until this plan is approved.

**Key constraints:**
- IBM Cloud Lite (free) plan — service availability must be verified before use.
- Student project — clarity and maintainability over complexity.
- No automatic application submission — human approval is required at every generation step.
- Initial data = a hand-curated JSON dataset of **5–6 verified** Indian government schemes (expanded later).
- Vector store = ChromaDB (local, in-process, free) for Phase 1; migrate to a cloud vector store when needed.

---

## System Architecture Decisions

### Why these choices were made

| Decision | Choice | Reason |
|---|---|---|
| Backend framework | FastAPI (Python) | Async support, automatic API docs, Pydantic validation, good IBM SDK support |
| Frontend framework | React + Vite | Fast dev server, component-based, modern JS tooling |
| AI model | IBM Granite via watsonx.ai | Mandatory requirement; Granite 13b-instruct available on Lite |
| Vector store (Phase 1) | ChromaDB (local) | Free, zero cloud quota, runs in-process, easy to swap later |
| Primary database | IBM Cloudant (NoSQL) | Available on Lite plan (1 GB free), good for JSON document storage |
| Document storage | IBM Cloud Object Storage (COS) | 25 GB free on Lite, suitable for uploaded PDFs |
| Deployment (Phase 9) | IBM Cloud Code Engine | Serverless container deployment, 100k vCPU-seconds/month free |
| Agent orchestration | Custom Python orchestrator (no heavy framework) | Keeps dependencies minimal; LangChain/CrewAI are optional upgrades later |

### IBM Cloud Lite Plan — Service Verification Checklist

Before implementing any IBM Cloud service, verify these items in your account dashboard at https://cloud.ibm.com/resources:

| Service | Free Tier Details | What to Verify |
|---|---|---|
| IBM watsonx.ai | Requires a project; Lite quota = limited token usage per month | Check if Granite models are listed under "Foundation Models" |
| IBM Cloudant | Lite plan = 1 GB storage, 20 reads/sec, 10 writes/sec | Confirm instance can be created in your region |
| IBM Cloud Object Storage | Lite = 25 GB storage, 2,000 Class A ops, 20,000 Class B ops/month | Check bucket creation is available |
| IBM Cloud Code Engine | Free tier = 100k vCPU-s and 200k GB-s/month | Verify project creation is available |

> **Action required:** Log in to https://cloud.ibm.com/catalog and confirm you can create instances of Cloudant, COS, and watsonx.ai before Phase 2 begins. Do not create them yet — just verify they appear in the catalog for your account region.

---

## Sub-Task 1 — Project Folder Structure and Repository Setup

**Status:** `[ ] pending`

**Intent:** Create the full project directory skeleton, configuration files, and version control setup. This establishes the foundation every other phase builds on.

**Expected Outcomes:**
- A complete folder hierarchy exists matching the architecture below.
- `.gitignore`, `.env.example`, and `README.md` are in place.
- Git repository is initialized.
- No application code exists yet — only empty placeholder files and configuration.

**Todo List:**
1. Create the root directory structure as defined in the Folder Structure section below.
2. Create `.gitignore` covering Python, Node.js, `.env`, `__pycache__`, `chroma_db/`, and OS files.
3. Create `.env.example` listing every environment variable with placeholder values and comments.
4. Create `README.md` with project title, purpose, tech stack summary, and setup instructions skeleton.
5. Run `git init` in the project root and make an initial commit.

**Folder Structure:**
```
FundWise-AI/
├── frontend/
│   ├── public/
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── services/          # API call helpers
│       ├── hooks/             # Custom React hooks
│       ├── context/           # React Context for auth/profile
│       ├── assets/
│       ├── App.jsx
│       └── main.jsx
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   │   ├── __init__.py
│   │   │   ├── discovery_agent.py
│   │   │   ├── eligibility_agent.py
│   │   │   ├── matching_agent.py
│   │   │   ├── proposal_agent.py
│   │   │   └── deadline_agent.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── routes/
│   │   │   │   ├── auth.py
│   │   │   │   ├── startups.py
│   │   │   │   ├── opportunities.py
│   │   │   │   ├── matching.py
│   │   │   │   ├── proposals.py
│   │   │   │   └── health.py
│   │   │   └── dependencies.py
│   │   ├── core/
│   │   │   ├── config.py      # Pydantic settings — reads from .env
│   │   │   ├── security.py    # JWT auth helpers
│   │   │   └── orchestrator.py
│   │   ├── models/
│   │   │   ├── user.py
│   │   │   ├── startup.py
│   │   │   ├── opportunity.py
│   │   │   ├── application.py
│   │   │   └── matching.py
│   │   ├── services/
│   │   │   ├── granite_service.py     # watsonx.ai Granite calls
│   │   │   ├── retrieval_service.py   # ChromaDB RAG retrieval
│   │   │   ├── cloudant_service.py    # Cloudant CRUD
│   │   │   ├── storage_service.py     # IBM COS uploads
│   │   │   └── embedding_service.py  # Embedding generation
│   │   └── main.py
│   ├── tests/
│   │   ├── test_agents.py
│   │   ├── test_api.py
│   │   └── test_services.py
│   ├── requirements.txt
│   └── Dockerfile
├── data/
│   ├── sample_opportunities.json      # Hand-curated verified schemes
│   └── schema/
│       └── opportunity_schema.json    # JSON Schema for validation
├── docs/
│   ├── architecture.md
│   ├── api_design.md
│   ├── agent_workflow.md
│   └── database_schema.md
├── .env.example
├── .gitignore
├── fundwise-ai-plan.md               # This file
└── README.md
```

**Relevant Context:** Fresh empty workspace — all files must be created from scratch.

---

## Sub-Task 2 — Database Schema Design

**Status:** `[ ] pending`

**Intent:** Define the complete data models for all entities, their fields, types, and relationships. This schema drives both the Cloudant document structure and the Pydantic models in FastAPI.

**Expected Outcomes:**
- A `docs/database_schema.md` file documenting every collection and its fields.
- Pydantic model files in `backend/app/models/` created (empty class stubs).
- Clear understanding of how documents relate to each other (via IDs, not foreign keys — Cloudant is a document store).

**Database: IBM Cloudant (Document Store)**

Cloudant is a NoSQL JSON document database. There are no tables — only "databases" (collections) containing JSON documents. Each document has a system-generated `_id` and `_rev` field.

### Collection: `users`

```json
{
  "_id": "usr_<uuid>",
  "type": "user",
  "name": "string",
  "email": "string (unique)",
  "password_hash": "string (bcrypt)",
  "created_at": "ISO8601 datetime",
  "is_active": true
}
```

### Collection: `startup_profiles`

```json
{
  "_id": "sp_<uuid>",
  "type": "startup_profile",
  "user_id": "usr_<uuid>",
  "startup_name": "string",
  "domain": "enum: agritech | edtech | healthtech | fintech | cleantech | manufacturing | other",
  "stage": "enum: idea | validation | early_stage | growth | scale",
  "location": {
    "city": "string",
    "state": "string",
    "country": "India"
  },
  "funding_requirement_inr": "number",
  "business_description": "string (max 2000 chars)",
  "team_size": "number",
  "incorporation_status": "enum: not_incorporated | registered | dpiit_recognized",
  "dpiit_number": "string | null",
  "created_at": "ISO8601 datetime",
  "updated_at": "ISO8601 datetime"
}
```

### Collection: `funding_opportunities`

```json
{
  "_id": "opp_<slug>",
  "type": "funding_opportunity",
  "title": "string",
  "organization": "string",
  "ministry": "string",
  "funding_amount_min_inr": "number | null",
  "funding_amount_max_inr": "number | null",
  "funding_type": "enum: grant | equity | loan | prize | incubation",
  "eligible_domains": ["array of domain enums or 'all'"],
  "eligible_stages": ["array of stage enums or 'all'"],
  "eligible_locations": ["array of state names or 'all_india'"],
  "eligibility_criteria": ["array of plain-text strings"],
  "mandatory_conditions": ["conditions that immediately disqualify if not met"],
  "required_documents": ["array of strings"],
  "deadline": "ISO8601 date | null",
  "is_rolling": "boolean (true = no fixed deadline)",
  "application_url": "string (official URL)",
  "official_source_url": "string",
  "last_verified": "ISO8601 date",
  "verified_by": "string (name of person who verified)",
  "is_active": "boolean",
  "tags": ["array of keyword strings"],
  "created_at": "ISO8601 datetime"
}
```

### Collection: `saved_opportunities`

```json
{
  "_id": "saved_<uuid>",
  "type": "saved_opportunity",
  "user_id": "usr_<uuid>",
  "opportunity_id": "opp_<slug>",
  "saved_at": "ISO8601 datetime",
  "notes": "string | null"
}
```

### Collection: `applications`

```json
{
  "_id": "app_<uuid>",
  "type": "application",
  "user_id": "usr_<uuid>",
  "startup_id": "sp_<uuid>",
  "opportunity_id": "opp_<slug>",
  "proposal_content": {
    "startup_summary": "string",
    "problem_statement": "string",
    "proposed_solution": "string",
    "project_description": "string",
    "funding_justification": "string"
  },
  "generation_metadata": {
    "model_used": "granite-13b-instruct",
    "generated_at": "ISO8601 datetime",
    "human_reviewed": false,
    "review_notes": "string | null"
  },
  "status": "enum: draft | reviewed | submitted | rejected",
  "created_at": "ISO8601 datetime",
  "updated_at": "ISO8601 datetime"
}
```

### Collection: `matching_results`

```json
{
  "_id": "match_<uuid>",
  "type": "matching_result",
  "user_id": "usr_<uuid>",
  "startup_id": "sp_<uuid>",
  "opportunity_id": "opp_<slug>",
  "scores": {
    "domain_match": "0.0–1.0",
    "stage_match": "0.0–1.0",
    "eligibility_match": "0.0–1.0",
    "location_match": "0.0–1.0",
    "funding_range_match": "0.0–1.0",
    "overall_score": "0.0–1.0"
  },
  "eligibility_status": "enum: eligible | possibly_eligible | not_eligible | insufficient_info",
  "mandatory_failed": ["list of mandatory conditions that failed"],
  "explanation": "string (plain language explanation)",
  "computed_at": "ISO8601 datetime"
}
```

**Todo List:**
1. Create `docs/database_schema.md` with the full schema documented above.
2. Create Pydantic model files (class stubs only) in `backend/app/models/`.
3. Document the index strategy: Cloudant design documents needed for email lookups, user_id lookups, and deadline queries.

**Relevant Context:** Cloudant is NOT a relational database. Cross-collection lookups are done by ID references and application-layer joins. Cloudant does NOT support vector search — vectors are stored in ChromaDB only.

---

## Sub-Task 3 — API Endpoint Design

**Status:** `[ ] pending`

**Intent:** Define every REST API endpoint the frontend will call, including request/response shapes, authentication requirements, and which agent or service each endpoint calls.

**Expected Outcomes:**
- A `docs/api_design.md` file with the complete endpoint reference.
- FastAPI route file stubs created (empty router objects, no logic yet).

### API Endpoint Reference

**Base URL:** `http://localhost:8000/api/v1`

#### Authentication (`/auth`)
| Method | Path | Description | Auth Required |
|---|---|---|---|
| POST | `/auth/register` | Create new user account | No |
| POST | `/auth/login` | Login, return JWT token | No |
| POST | `/auth/logout` | Invalidate token | Yes |
| GET | `/auth/me` | Get current user info | Yes |

#### Startup Profile (`/startups`)
| Method | Path | Description | Auth Required |
|---|---|---|---|
| POST | `/startups/profile` | Create startup profile | Yes |
| GET | `/startups/profile` | Get own profile | Yes |
| PUT | `/startups/profile` | Update profile | Yes |

#### Funding Opportunities (`/opportunities`)
| Method | Path | Description | Auth Required |
|---|---|---|---|
| GET | `/opportunities` | List all active opportunities (paginated) | No |
| GET | `/opportunities/{id}` | Get single opportunity detail | No |
| GET | `/opportunities/search` | Search by keyword/filter | No |
| GET | `/opportunities/deadlines` | Upcoming deadlines (sorted) | No |

#### Matching (`/matching`)
| Method | Path | Description | Auth Required |
|---|---|---|---|
| POST | `/matching/run` | Run matching for current startup profile | Yes |
| GET | `/matching/results` | Get cached matching results | Yes |
| GET | `/matching/compare` | Compare selected opportunities side-by-side | Yes |

#### Proposals (`/proposals`)
| Method | Path | Description | Auth Required |
|---|---|---|---|
| POST | `/proposals/generate` | Generate proposal draft using Granite | Yes |
| GET | `/proposals/{id}` | Get a generated proposal | Yes |
| PUT | `/proposals/{id}` | Save human-edited version | Yes |
| GET | `/proposals` | List all proposals for user | Yes |

#### Saved Opportunities (`/saved`)
| Method | Path | Description | Auth Required |
|---|---|---|---|
| POST | `/saved/{opportunity_id}` | Save an opportunity | Yes |
| DELETE | `/saved/{opportunity_id}` | Remove from saved | Yes |
| GET | `/saved` | List all saved opportunities | Yes |

#### Documents (`/documents`)
| Method | Path | Description | Auth Required |
|---|---|---|---|
| POST | `/documents/upload` | Upload a PDF to COS | Yes |
| GET | `/documents` | List uploaded documents | Yes |

#### System (`/health`)
| Method | Path | Description | Auth Required |
|---|---|---|---|
| GET | `/health` | Health check — returns service status | No |
| GET | `/health/services` | Check IBM Cloud service connectivity | No |

**Todo List:**
1. Create `docs/api_design.md` with the complete endpoint table.
2. Create FastAPI route file stubs in `backend/app/api/routes/` — each file has an `APIRouter` instance and a single placeholder endpoint returning `{"status": "not implemented"}`.

---

## Sub-Task 4 — Agent Workflow Design

**Status:** `[ ] pending`

**Intent:** Define exactly what each agent does, what inputs it receives, what outputs it produces, and how the orchestrator coordinates them.

**Expected Outcomes:**
- A `docs/agent_workflow.md` file documenting each agent's contract.
- Stub files in `backend/app/agents/` with class definitions but no logic.

### Agent Contracts

#### 1. FundingDiscoveryAgent
- **Input:** None (reads from ChromaDB + Cloudant opportunity collection)
- **Output:** `List[Opportunity]` — filtered list of active, non-expired opportunities
- **Responsibility:** Return verified opportunities from the data store. In Phase 4+, this will also trigger re-indexing of the curated dataset.
- **Does NOT:** Scrape live websites without explicit permission checking.

#### 2. EligibilityEvaluationAgent
- **Input:** `StartupProfile`, `Opportunity`
- **Output:** `EligibilityResult` — status (eligible/possibly/not/insufficient), mandatory_failed list, explanation string
- **Responsibility:** Deterministic rule-based checks first (stage, domain, location, mandatory conditions), then uses Granite only to interpret ambiguous or free-text eligibility criteria.
- **Important rule:** A failed mandatory condition sets status to `not_eligible` regardless of other scores.

#### 3. OpportunityMatchingAgent
- **Input:** `StartupProfile`, `List[Opportunity]`, `List[EligibilityResult]`
- **Output:** `List[MatchingResult]` — scored and ranked opportunities
- **Scoring weights:**
  - Domain match: 25%
  - Startup stage: 25%
  - Eligibility match: 30%
  - Location match: 10%
  - Funding range match: 10%
- **Responsibility:** Calculate scores using deterministic logic. Never inflate a score for an opportunity where mandatory conditions failed.

#### 4. ProposalGenerationAgent
- **Input:** `StartupProfile`, `Opportunity`, `List[MatchingResult]` (for context)
- **Output:** `ProposalDraft` — structured draft with sections, flagged missing info, and generation metadata
- **Responsibility:** Calls IBM Granite via watsonx.ai with a structured prompt. Marks all output as "AI-generated draft — requires human review". Flags fields where startup data was missing.
- **Does NOT:** Auto-submit anything.

#### 5. DeadlineMonitoringAgent
- **Input:** `List[Opportunity]`, current date
- **Output:** `DeadlineSummary` — upcoming (within 30 days), expiring soon (within 7 days), expired list
- **Responsibility:** Pure date arithmetic. No LLM calls.

#### 6. AgentOrchestrator
- **Input:** `user_id`, `action` (enum: `run_matching` | `generate_proposal` | `get_deadlines`)
- **Responsibility:** Load startup profile from Cloudant → dispatch to appropriate agents in order → aggregate results → return unified response
- **Flow for `run_matching`:**
  1. Load startup profile
  2. Call DiscoveryAgent → get opportunities
  3. Call EligibilityAgent for each opportunity (can be parallelized)
  4. Call MatchingAgent with all results
  5. Call DeadlineAgent on the matched set
  6. Return ranked, annotated list

**Todo List:**
1. Create `docs/agent_workflow.md` with the full agent contract documentation.
2. Create stub Python files for all 5 agents + orchestrator in `backend/app/agents/` — class definition, `__init__`, and method signatures with docstrings, no implementation.

---

## Sub-Task 5 — RAG Pipeline Design

**Status:** `[ ] pending`

**Intent:** Define the full Retrieval-Augmented Generation pipeline that grounds Granite's answers in verified funding data, preventing hallucination of grant details.

**Expected Outcomes:**
- A `docs/architecture.md` section documenting the RAG pipeline steps.
- Understanding of which services each step uses.

### RAG Pipeline Steps

| Step | Action | Service/Tool Used |
|---|---|---|
| 1 | Load `sample_opportunities.json` | Python file I/O |
| 2 | Extract text from each opportunity's fields | Python string processing |
| 3 | Chunk documents (each opportunity = one chunk initially) | Python |
| 4 | Attach metadata (id, source_url, deadline, domain, stage) | Python dict |
| 5 | Generate embeddings for each chunk | IBM Granite embedding model or sentence-transformers |
| 6 | Store embeddings + metadata in ChromaDB | ChromaDB (local) |
| 7 | At query time: embed the user's startup profile description | Same embedding model |
| 8 | Retrieve top-k most relevant chunks from ChromaDB | ChromaDB similarity search |
| 9 | Build a prompt: system context + retrieved chunks + user question | Python string template |
| 10 | Call IBM Granite via watsonx.ai with the prompt | `ibm-watsonx-ai` Python SDK |
| 11 | Parse the response and extract structured answer | Python |
| 12 | Return answer + source references (opportunity IDs + URLs) | FastAPI response |

**Embedding model decision:** IBM watsonx.ai provides embedding endpoints. If quota is tight, `sentence-transformers/all-MiniLM-L6-v2` (open-source, runs locally, free) is an acceptable fallback. Plan for IBM embeddings first; fall back if quota is exhausted.

**Todo List:**
1. Add RAG pipeline section to `docs/architecture.md`.
2. Create stub `backend/app/services/retrieval_service.py` and `backend/app/services/embedding_service.py`.

---

## Sub-Task 6 — Sample Data Schema and Seed File

**Status:** `[ ] pending`

**Intent:** Define the JSON schema for the hand-curated funding dataset and create a template that you will fill with verified real data.

**Expected Outcomes:**
- `data/schema/opportunity_schema.json` — JSON Schema for validation.
- `data/sample_opportunities.json` — Template with 2–3 placeholder entries clearly marked as TEMPLATE (you will replace these with verified real data).
- A checklist of 10–15 real Indian government schemes to research and verify.

### Schemes to Research and Verify (Your Homework Before Phase 4)

Start with these **5–6 schemes** — the most widely applicable Indian government schemes across domains and stages. For each, record: official name, ministry, funding amount, eligible domains, eligible stages, deadline type (rolling/annual), official URL, and eligibility conditions.

1. Startup India Seed Fund Scheme (SISFS) — `https://seedfund.startupindia.gov.in`
2. Atal Innovation Mission (AIM) — Atal Incubation Centres — `https://aim.gov.in`
3. BIRAC BIONEST — `https://birac.nic.in`
4. DST NIDHI Prayas — `https://nidhi.dst.gov.in`
5. Ministry of MSME — CGTMSE Credit Guarantee — `https://www.cgtmse.in`
6. Technology Development Board (TDB) Startup Grant — `https://tdb.gov.in`

> **Important:** Only add an entry to `sample_opportunities.json` after you have personally verified it from the official government website. Record the URL and date you verified it in the `official_source_url` and `last_verified` fields.

**Todo List:**
1. Create `data/schema/opportunity_schema.json`.
2. Create `data/sample_opportunities.json` with 2–3 template placeholder entries.
3. Begin researching the schemes listed above (this is manual work for you between phases).

---

## Sub-Task 7 — Environment Configuration Design

**Status:** `[ ] pending`

**Intent:** Define every environment variable the application needs, with documentation for where to find each value in IBM Cloud.

**Expected Outcomes:**
- `.env.example` file with all variables, placeholder values, and comments explaining where to get each value.
- `backend/app/core/config.py` stub using Pydantic `BaseSettings`.

### Required Environment Variables

```bash
# ── IBM watsonx.ai ──────────────────────────────────────────────
IBM_WATSONX_API_KEY=your_ibm_cloud_api_key
IBM_WATSONX_PROJECT_ID=your_watsonx_project_id
IBM_WATSONX_URL=https://us-south.ml.cloud.ibm.com

# ── IBM Cloudant ─────────────────────────────────────────────────
CLOUDANT_URL=https://your-instance.cloudantnosqldb.appdomain.cloud
CLOUDANT_API_KEY=your_cloudant_api_key
CLOUDANT_DB_PREFIX=fundwise

# ── IBM Cloud Object Storage ──────────────────────────────────────
COS_API_KEY=your_cos_api_key
COS_INSTANCE_CRN=crn:v1:bluemix:public:cloud-object-storage:...
COS_BUCKET_NAME=fundwise-documents
COS_ENDPOINT=https://s3.us-south.cloud-object-storage.appdomain.cloud

# ── Application Security ──────────────────────────────────────────
JWT_SECRET_KEY=generate_a_long_random_string_here
JWT_ALGORITHM=HS256
JWT_EXPIRY_MINUTES=60

# ── Application Settings ──────────────────────────────────────────
APP_ENV=development
APP_HOST=0.0.0.0
APP_PORT=8000
CORS_ORIGINS=http://localhost:5173

# ── ChromaDB (local vector store) ────────────────────────────────
CHROMA_PERSIST_DIRECTORY=./chroma_db

# ── Logging ──────────────────────────────────────────────────────
LOG_LEVEL=INFO
```

**Todo List:**
1. Create `.env.example` with all variables above plus inline comments.
2. Create `backend/app/core/config.py` stub with Pydantic `BaseSettings` class.
3. Confirm `.env` is in `.gitignore` (never commit secrets).

---

## Phase Roadmap (Updated for Confirmed Constraints)

| Phase | Title | Prerequisite |
|---|---|---|
| Phase 1 | Planning and Architecture | ✅ This document |
| Phase 2 | IBM Cloud Setup | Lite account confirmed, watsonx.ai catalog check done |
| Phase 3 | Backend Foundation | Phase 2 credentials available |
| Phase 4 | Funding Data and Ingestion | Schemes researched and verified manually |
| Phase 5 | Granite + RAG Integration | watsonx.ai API key confirmed working |
| Phase 6 | Agent Development | Phase 3 + Phase 5 complete |
| Phase 7 | Frontend | Phase 6 API endpoints returning real data |
| Phase 8 | Integration + Testing | All agents functional |
| Phase 9 | Deployment | Phase 8 all tests passing |

---

## Open Questions / Decisions Deferred to Later Phases

1. **Embedding model:** IBM Granite embedding vs. `sentence-transformers` — decide in Phase 5 based on actual watsonx.ai Lite quota.
2. **ChromaDB migration path:** If this needs to go to production, migrate to a managed vector DB (Milvus, Weaviate, or IBM Watson Discovery). Decide after assessing Lite quotas in Phase 2.
3. **Authentication:** JWT is sufficient for the university demo. OAuth/SSO is a Phase 9+ enhancement.
4. **Frontend deployment:** IBM Cloud Static Web Apps or Vercel free tier — decide in Phase 9.
5. **Live web scraping:** Only add if official portals permit automated access (check robots.txt and terms of service). Do not build until Phase 8+.

---

*This plan was created during Phase 1 — Planning and Architecture.*
*Status: Awaiting user approval before any code is written.*
