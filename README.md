# FundWise AI

An intelligent, agentic AI-powered funding finder for Indian startups — built for AICTE 2026 Problem Statement #18.

## What It Does

FundWise AI helps startups discover, evaluate, and apply for Indian government grants and funding schemes. It uses IBM Granite (via watsonx.ai) and a RAG (Retrieval-Augmented Generation) pipeline to:

- Match a startup's profile against verified funding opportunities
- Evaluate eligibility with deterministic rule-based checks
- Rank opportunities by relevance
- Generate customized proposal drafts (with mandatory human review)
- Track application deadlines

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18 + Vite |
| Backend | Python 3.11 + FastAPI |
| AI Model | IBM Granite via watsonx.ai Runtime |
| Vector Store | ChromaDB (local) |
| Database | IBM Cloudant (NoSQL) |
| File Storage | IBM Cloud Object Storage |
| Deployment | IBM Cloud Code Engine |

## Project Structure

```
FundWise-AI/
├── frontend/          # React + Vite frontend
├── backend/           # FastAPI backend
│   ├── app/
│   │   ├── agents/    # 5 specialized AI agents
│   │   ├── api/       # REST API routes
│   │   ├── core/      # Config, security, orchestrator
│   │   ├── models/    # Pydantic data models
│   │   └── services/  # IBM Cloud service integrations
│   └── tests/
├── data/              # Curated funding opportunity dataset
└── docs/              # Architecture and API documentation
```

## Setup Instructions

### Prerequisites

- Python 3.11+
- Node.js 18+
- An IBM Cloud account (Lite plan is sufficient)

### 1. Clone and configure environment

```bash
git clone <repo-url>
cd FundWise-AI
cp .env.example .env
# Edit .env and fill in your IBM Cloud credentials
```

### 2. Backend setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 3. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

### 4. Verify the setup

- Backend health check: http://localhost:8000/api/v1/health
- Frontend: http://localhost:5173
- API docs (auto-generated): http://localhost:8000/docs

## IBM Cloud Services Required

| Service | Plan | Purpose |
|---|---|---|
| watsonx.ai Runtime | Lite (Free) | IBM Granite model access |
| IBM Cloudant | Lite (Free) | Main document database |
| IBM Cloud Object Storage | Lite (Free) | Uploaded PDF storage |

> See `docs/architecture.md` for setup instructions for each service.

## Important Notes

- This system is an **assistant**, not an auto-submission bot
- All AI-generated proposals require **human review** before use
- Funding data is hand-verified — never invented by AI
- API keys are stored only in `.env` (never committed to Git)

## Documentation

- [Architecture](docs/architecture.md)
- [API Design](docs/api_design.md)
- [Agent Workflow](docs/agent_workflow.md)
- [Database Schema](docs/database_schema.md)

## Project Phase

Currently in **Phase 1 — Planning and Architecture**.
See [`fundwise-ai-plan.md`](fundwise-ai-plan.md) for the full implementation roadmap.
