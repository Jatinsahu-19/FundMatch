"""
FundWise AI — IBM Granite Service
Handles all calls to IBM Granite via the watsonx.ai SDK.

Three capabilities:
  1. generate_text()         — General text generation (used by proposal agent)
  2. check_eligibility()     — Interpret free-text eligibility criteria
  3. answer_with_rag()       — Answer a question grounded in retrieved opportunity data
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Shared watsonx.ai client (lazy-loaded)
_wx_client = None


def _require_configured():
    """Fail fast with an actionable message when watsonx.ai env vars are missing.

    Without this, the SDK raises the cryptic ``api_key value cannot be ''``
    error deep inside the client constructor.
    """
    from app.core.config import settings

    missing = []
    if not settings.ibm_watsonx_api_key:
        missing.append("IBM_WATSONX_API_KEY")
    if not settings.ibm_watsonx_project_id:
        missing.append("IBM_WATSONX_PROJECT_ID")
    if missing:
        raise RuntimeError(
            "IBM watsonx.ai is not configured: set "
            + ", ".join(missing)
            + " in backend/.env and restart the backend."
        )


def _get_client():
    """Return a shared watsonx.ai APIClient, creating it if needed."""
    global _wx_client
    if _wx_client is None:
        _require_configured()
        from ibm_watsonx_ai import APIClient, Credentials
        from app.core.config import settings
        credentials = Credentials(
            url=settings.ibm_watsonx_url,
            api_key=settings.ibm_watsonx_api_key,
        )
        _wx_client = APIClient(
            credentials=credentials,
            project_id=settings.ibm_watsonx_project_id,
        )
        logger.info("watsonx.ai client initialized.")
    return _wx_client


def generate_text(
    prompt: str,
    max_new_tokens: int = 800,
    temperature: float = 0.7,
    stop_sequences: Optional[list] = None,
) -> str:
    """
    Call IBM Granite to generate text from a prompt.

    Args:
        prompt:          The full prompt string.
        max_new_tokens:  Maximum tokens to generate.
        temperature:     0.0 = deterministic, 1.0 = creative.
        stop_sequences:  List of strings that stop generation early.

    Returns:
        Generated text string.

    Raises:
        RuntimeError if the API call fails.
    """
    from ibm_watsonx_ai.foundation_models import ModelInference
    from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams
    from app.core.config import settings

    client = _get_client()

    params = {
        GenParams.MAX_NEW_TOKENS: max_new_tokens,
        GenParams.TEMPERATURE: temperature,
        GenParams.REPETITION_PENALTY: 1.1,
    }
    if stop_sequences:
        params[GenParams.STOP_SEQUENCES] = stop_sequences

    model = ModelInference(
        model_id=settings.ibm_granite_model_id,
        api_client=client,
        params=params,
    )

    try:
        response = model.generate_text(prompt=prompt)
        return response.strip()
    except Exception as e:
        logger.error(f"Granite generate_text failed: {e}")
        raise RuntimeError(f"IBM Granite API error: {e}")


def check_eligibility(
    startup_description: str,
    eligibility_criterion: str,
) -> dict:
    """
    Ask Granite to interpret whether a startup meets a free-text eligibility criterion.
    Used by EligibilityAgent for criteria that cannot be checked deterministically.

    Returns:
        dict with keys: result (satisfied/possibly_satisfied/not_satisfied/cannot_determine),
                        explanation (plain English).
    """
    prompt = f"""You are an eligibility checker for Indian government startup funding schemes.

STARTUP DESCRIPTION:
{startup_description}

ELIGIBILITY CRITERION:
{eligibility_criterion}

Based ONLY on the information provided, assess whether this startup satisfies this criterion.
Respond with EXACTLY this format:
RESULT: <one of: satisfied | possibly_satisfied | not_satisfied | cannot_determine>
EXPLANATION: <one sentence explanation>"""

    try:
        response = generate_text(prompt, max_new_tokens=100, temperature=0.1)

        result = "cannot_determine"
        explanation = response

        for line in response.split("\n"):
            line = line.strip()
            if line.startswith("RESULT:"):
                val = line.replace("RESULT:", "").strip().lower()
                if val in ("satisfied", "possibly_satisfied", "not_satisfied", "cannot_determine"):
                    result = val
            elif line.startswith("EXPLANATION:"):
                explanation = line.replace("EXPLANATION:", "").strip()

        return {"result": result, "explanation": explanation}

    except Exception as e:
        logger.error(f"Granite eligibility check failed: {e}")
        return {"result": "cannot_determine", "explanation": f"AI check failed: {e}"}


def answer_with_rag(
    question: str,
    rag_context: str,
    startup_context: Optional[str] = None,
) -> dict:
    """
    Answer a question about funding opportunities grounded in RAG context.

    Args:
        question:        The user's question.
        rag_context:     Retrieved opportunity text from retrieval_service.
        startup_context: Optional startup profile summary for personalization.

    Returns:
        dict with keys: answer (str),
                        sources (list of {title, url} dicts parsed from the
                        RAG context; url is None when no valid http(s) URL
                        was present in the retrieved metadata).
    """
    startup_section = ""
    if startup_context:
        startup_section = f"\nSTARTUP PROFILE:\n{startup_context}\n"

    prompt = f"""You are FundWise AI, an intelligent assistant that helps Indian startups find government funding.
You ONLY use information from the provided funding opportunity data. 
You NEVER invent grants, amounts, deadlines, or eligibility criteria.
If information is not available, say so clearly.
{startup_section}
{rag_context}

QUESTION: {question}

Provide a clear, accurate answer based ONLY on the funding opportunity data above.
If you reference a specific scheme, mention its official source URL.
ANSWER:"""

    try:
        response = generate_text(prompt, max_new_tokens=500, temperature=0.3)

        # Extract structured sources from the rag_context. Context blocks
        # look like: "[1] <title>" / "Source: <url>" / "Verified: <date>".
        # Return objects ({title, url}), NOT bare URL strings — the frontend
        # renders s.title/s.url. Never invent a URL: only keep http(s) values
        # actually present in the retrieved metadata.
        import re

        sources = []
        current_title = None
        for line in rag_context.split("\n"):
            m = re.match(r"^\[\d+\]\s+(.*)$", line.strip())
            if m:
                current_title = m.group(1).strip()
            elif line.startswith("Source: "):
                raw_url = line.replace("Source: ", "").strip()
                url = raw_url if raw_url.startswith(("http://", "https://")) else None
                sources.append({"title": current_title, "url": url})
                current_title = None

        return {"answer": response, "sources": sources}

    except Exception as e:
        logger.error(f"Granite RAG answer failed: {e}")
        if "is not configured" in str(e):
            raise
        return {
            "answer": f"Unable to generate answer: {e}",
            "sources": [],
        }


def generate_proposal_section(
    section_name: str,
    opportunity: dict,
    startup_profile: dict,
) -> str:
    """
    Generate a single proposal section using Granite.
    Called by ProposalGenerationAgent for each of the 5 sections.

    Args:
        section_name:    One of: startup_summary, problem_statement,
                         proposed_solution, project_description, funding_justification
        opportunity:     Full opportunity dict from Cloudant.
        startup_profile: Full startup profile dict from Cloudant.

    Returns:
        Generated text for the section. Missing info is flagged as [MISSING: description].
    """
    section_instructions = {
        "startup_summary": (
            "Write a 2-3 sentence professional summary of this startup "
            "suitable for a government funding application."
        ),
        "problem_statement": (
            "Write a clear problem statement (3-4 sentences) describing "
            "the market gap or challenge this startup addresses."
        ),
        "proposed_solution": (
            "Write a proposed solution section (3-4 sentences) describing "
            "how the startup's product or service addresses the problem."
        ),
        "project_description": (
            "Write a project description (4-5 sentences) explaining what "
            "will be accomplished with the requested funding."
        ),
        "funding_justification": (
            "Write a funding justification (3-4 sentences) explaining why "
            "this startup needs the requested amount and how it will be used."
        ),
    }

    instruction = section_instructions.get(
        section_name,
        f"Write the {section_name} section for this funding application."
    )

    prompt = f"""You are helping write a funding application for an Indian government scheme.
Use ONLY the information provided. Flag any missing information with [MISSING: description].
Do NOT invent facts, amounts, or achievements.

FUNDING SCHEME: {opportunity.get('title', '')}
ORGANIZATION: {opportunity.get('organization', '')}
REQUIRED DOCUMENTS: {', '.join(opportunity.get('required_documents', []))}

STARTUP NAME: {startup_profile.get('startup_name', '[MISSING: startup name]')}
DOMAIN: {startup_profile.get('domain', '[MISSING: domain]')}
STAGE: {startup_profile.get('stage', '[MISSING: stage]')}
LOCATION: {startup_profile.get('location', {}).get('city', '')} {startup_profile.get('location', {}).get('state', '')}
BUSINESS DESCRIPTION: {startup_profile.get('business_description', '[MISSING: business description]')}
TEAM SIZE: {startup_profile.get('team_size', '[MISSING: team size]')}
FUNDING REQUIRED: Rs {startup_profile.get('funding_requirement_inr', '[MISSING: amount]'):,} if isinstance({startup_profile.get('funding_requirement_inr', 0)}, int) else startup_profile.get('funding_requirement_inr', '[MISSING: amount]')

TASK: {instruction}

THIS IS AN AI-GENERATED DRAFT — REQUIRES HUMAN REVIEW BEFORE USE.

SECTION TEXT:"""

    try:
        return generate_text(prompt, max_new_tokens=250, temperature=0.5)
    except Exception as e:
        return f"[ERROR: Could not generate this section — {e}]"
