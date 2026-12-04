# FundWise AI — System Architecture

## High-Level Architecture

FundWise AI is a three-tier application:

```
React Frontend  →  FastAPI Backend  →  IBM Cloud Services
                        ↓
                  Agent Orchestrator
                  ↙  ↙  ↓  ↘  ↘
         Discovery  Eligibility  Matching  Proposal  Deadline
           Agent      Agent      Agent     Agent     Agent
              ↓          ↓         ↓        ↓          ↓
           Cloudant   Cloudant  Cloudant  Granite   Date Math
           ChromaDB             ChromaDB  ChromaDB
```

---

## RAG Pipeline

Retrieval-Augmented Generation (RAG) prevents IBM Granite from hallucinating grant details. Instead of asking Granite to recall funding information from its training data (which may be outdated or wrong), we:

1. Store verified funding data in ChromaDB as text embeddings.
2. At query time, retrieve the most relevant opportunity text.
3. Put that text directly into the prompt sent to Granite.
4. Granite generates answers grounded in evidence we provide.

### Step-by-Step Pipeline

| Step | What Happens | Where |
|---|---|---|
| 1 | Load `data/sample_opportunities.json` | Python file I/O |
| 2 | For each opportunity, build a text document from its fields | `embedding_service.py` |
| 3 | Chunk the document (each opportunity = one chunk initially) | `embedding_service.py` |
| 4 | Attach metadata: id, source_url, deadline, domain, stage | Python dict |
| 5 | Generate an embedding vector for each chunk | IBM Granite embedding endpoint or `sentence-transformers` |
| 6 | Store the vector + metadata + text in ChromaDB | `retrieval_service.py` |
| 7 | At query time: embed the startup's profile description | Same embedding model |
| 8 | Search ChromaDB for top-k most similar chunks | `retrieval_service.py` |
| 9 | Build a prompt: system instructions + retrieved chunks + question | `granite_service.py` |
| 10 | Call IBM Granite via watsonx.ai SDK | `granite_service.py` |
| 11 | Parse the response and extract the structured answer | `granite_service.py` |
| 12 | Return answer + source references (opportunity IDs + URLs) | FastAPI route |

### Embedding Model Decision

**Primary:** IBM Granite embedding endpoint via watsonx.ai (uses your token quota).

**Fallback:** `sentence-transformers/all-MiniLM-L6-v2` — open-source, runs locally, free, no quota. Use this if watsonx.ai Lite token quota is tight during development. Decision made in Phase 5 after testing actual quota consumption.

---

## IBM Cloud Services

| Service | Role | Lite Quota |
|---|---|---|
| watsonx.ai Runtime | IBM Granite model calls for proposal generation and eligibility interpretation | 300,000 tokens/month |
| IBM Cloudant | Main document database — users, profiles, opportunities, applications | 1 GB storage, 20 reads/sec |
| IBM Cloud Object Storage | Uploaded PDFs (business plans, project reports) | 25 GB storage |

---

## Local Services

| Service | Role | Cost |
|---|---|---|
| ChromaDB | Vector embeddings for RAG similarity search | Free (runs in-process) |
| FastAPI dev server | Backend API server during development | Free |
| Vite dev server | Frontend development server | Free |

---

## Security Architecture

- **API keys** are stored only in `.env` on the server — never in frontend code or Git.
- **JWT tokens** authenticate users. Token expiry is set to 60 minutes.
- **Passwords** are hashed with bcrypt before storage in Cloudant.
- **User data** is isolated — queries always filter by `user_id` to prevent cross-user data access.
- **Proposal drafts** are marked `human_reviewed: false` until the user explicitly approves them.

---

## Development vs Production

| Aspect | Development | Production |
|---|---|---|
| Backend | `uvicorn --reload` (local) | IBM Code Engine container |
| Frontend | Vite dev server on port 5173 | Static hosting (IBM Cloud or Vercel) |
| ChromaDB | Local folder `./chroma_db/` | Migrate to managed vector DB |
| Cloudant | Same instance (Lite) | Upgrade if storage limit reached |
