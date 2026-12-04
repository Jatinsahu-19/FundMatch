# FundWise AI — Agent Workflow

## Overview

FundWise AI uses 5 specialized agents coordinated by a central orchestrator. Each agent has a single, clearly defined responsibility. Agents are plain Python classes — no heavy framework dependency.

---

## Agent 1: FundingDiscoveryAgent

**File:** `backend/app/agents/discovery_agent.py`

**Responsibility:** Return the list of verified, active funding opportunities from the data store.

**Input:** Optional filters (domain, stage, location).

**Output:** `List[OpportunityInDB]`

**How it works:**
1. Query Cloudant `fundwise_funding_opportunities` for documents where `is_active = true`.
2. Filter out opportunities where `deadline` is in the past (unless `is_rolling = true`).
3. Apply any domain/stage filters if provided.
4. Return the filtered list.

**What it does NOT do:** Scrape live websites. All data comes from the verified curated dataset loaded in Phase 4.

---

## Agent 2: EligibilityEvaluationAgent

**File:** `backend/app/agents/eligibility_agent.py`

**Responsibility:** Check whether a startup meets the eligibility requirements for one opportunity.

**Input:** `StartupProfileInDB`, `OpportunityInDB`

**Output:** `EligibilityResult` (a dict with status, mandatory_failed list, explanation)

**How it works (order matters):**

1. **Mandatory condition check (deterministic):**
   - For each item in `opportunity.mandatory_conditions`, check if the startup satisfies it.
   - If ANY mandatory condition fails → `status = "not_eligible"`, add to `mandatory_failed`.
   - Return immediately without further scoring.

2. **Standard eligibility checks (deterministic):**
   - Stage check: is `startup.stage` in `opportunity.eligible_stages` or `"all"`?
   - Domain check: is `startup.domain` in `opportunity.eligible_domains` or `"all"`?
   - Location check: is `startup.location.state` in `opportunity.eligible_locations` or `"all_india"`?
   - Incorporation check: does the startup's status satisfy any stated requirement?

3. **Free-text criteria (Granite-assisted, Phase 5+):**
   - For eligibility criteria that are free-text paragraphs (not simple field checks), call IBM Granite with a structured prompt.
   - Granite returns: `satisfied | possibly_satisfied | not_satisfied | cannot_determine`.
   - If result is `cannot_determine` → flag as `insufficient_info`.

4. **Final status:**
   - All deterministic checks pass + all Granite checks pass → `eligible`
   - Any check is `possibly_satisfied` → `possibly_eligible`
   - Any check is `cannot_determine` → `insufficient_info`
   - Any check fails → `not_eligible`

---

## Agent 3: OpportunityMatchingAgent

**File:** `backend/app/agents/matching_agent.py`

**Responsibility:** Calculate a relevance score for each opportunity and rank them.

**Input:** `StartupProfileInDB`, `List[OpportunityInDB]`, `List[EligibilityResult]`

**Output:** `List[MatchingResult]` sorted by `overall_score` descending

**Scoring formula (all deterministic — no LLM calls):**

```
overall_score = (
    domain_match    * 0.25 +
    stage_match     * 0.25 +
    eligibility_match * 0.30 +
    location_match  * 0.10 +
    funding_range_match * 0.10
)
```

**Individual score calculation:**

| Score | How |
|---|---|
| `domain_match` | 1.0 if domain matches or `"all"`, 0.0 otherwise |
| `stage_match` | 1.0 if stage matches or `"all"`, 0.0 otherwise |
| `eligibility_match` | (passed conditions) / (total conditions), 0 if mandatory failed |
| `location_match` | 1.0 if state matches or `"all_india"`, 0.5 if country matches |
| `funding_range_match` | 1.0 if requirement within range, 0.5 if partially overlapping, 0.0 if outside |

**Rule:** An opportunity where `mandatory_failed` is non-empty gets `eligibility_match = 0.0` regardless of other scores. The mandatory failure is surfaced prominently in the response.

---

## Agent 4: ProposalGenerationAgent

**File:** `backend/app/agents/proposal_agent.py`

**Responsibility:** Generate a customized proposal draft using IBM Granite, grounded in verified opportunity data and the startup's profile.

**Input:** `StartupProfileInDB`, `OpportunityInDB`

**Output:** `ApplicationInDB` with `status = "draft"` and `human_reviewed = False`

**How it works:**
1. Build a structured prompt containing:
   - The opportunity title, funding amount, eligibility criteria, and required documents.
   - The startup's domain, stage, description, and team details.
   - Instructions to generate each of the 5 proposal sections.
   - Explicit instruction to flag missing information with `[MISSING: ...]`.
2. Call IBM Granite via `granite_service.py`.
3. Parse the response into the `ProposalContent` structure.
4. Return the draft with `human_reviewed = False` and a warning message.

**What it does NOT do:**
- Submit anything.
- Invent grant details not provided in the prompt.
- Remove the human review requirement.

---

## Agent 5: DeadlineMonitoringAgent

**File:** `backend/app/agents/deadline_agent.py`

**Responsibility:** Categorize opportunities by deadline urgency.

**Input:** `List[OpportunityInDB]`, `reference_date` (default: today)

**Output:**
```python
{
  "expired": [...],           # deadline < today
  "expiring_soon": [...],     # deadline within 7 days
  "upcoming": [...],          # deadline within 30 days
  "rolling": [...],           # is_rolling = True
  "future": [...]             # deadline > 30 days away
}
```

**No LLM calls** — this is pure date arithmetic in Python.

---

## Agent Orchestrator

**File:** `backend/app/core/orchestrator.py`

**Responsibility:** Load the user's context from Cloudant and coordinate the agents in the correct order.

### Flow: `run_matching`

```
1. Load StartupProfile from Cloudant (by user_id)
2. Call DiscoveryAgent → List[Opportunity]
3. For each Opportunity, call EligibilityAgent → List[EligibilityResult]
   (these can run concurrently using asyncio.gather in Phase 6)
4. Call MatchingAgent with profile + opportunities + eligibility results
5. Call DeadlineAgent on the matched opportunity set
6. Save results to fundwise_matching_results in Cloudant
7. Return ranked, annotated MatchingResponse
```

### Flow: `generate_proposal`

```
1. Load StartupProfile from Cloudant
2. Load Opportunity from Cloudant
3. Call ProposalGenerationAgent
4. Save ApplicationInDB to Cloudant
5. Return ApplicationResponse with human_reviewed = False warning
```

### Flow: `get_deadlines`

```
1. Call DiscoveryAgent → all active opportunities
2. Call DeadlineAgent
3. Return DeadlineSummary
```
