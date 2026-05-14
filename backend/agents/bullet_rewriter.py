import os
from typing import Iterable

from dotenv import load_dotenv
import google.generativeai as genai


SYSTEM_PROMPT = """
You rewrite resume bullets for an AI Job Application Assistant.

Rules:
- Keep one bullet in and one bullet out.
- Use stronger action verbs.
- Add ATS keywords naturally.
- Add measurable impact only when it is reasonable.
- Keep the rewritten bullet concise.
- Return only the rewritten bullet text.
- Do not use markdown.
- Do not include explanations.
""".strip()


def _get_model():
    """Create a Gemini model using GEMINI_API_KEY loaded from .env."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")

    genai.configure(api_key=api_key)
    return genai.GenerativeModel("gemini-2.5-flash")


def _normalize_keywords(job_keywords: Iterable) -> list[str]:
    """Clean keyword input into a short unique list for the prompt."""
    if job_keywords is None:
        return []

    if not isinstance(job_keywords, list):
        raise ValueError("job_keywords must be a list.")

    normalized = []
    seen = set()

    for keyword in job_keywords:
        cleaned = str(keyword).strip()
        key = cleaned.lower()

        if cleaned and key not in seen:
            normalized.append(cleaned)
            seen.add(key)

    return normalized


def _clean_rewritten_bullet(text: str) -> str:
    """Remove common model formatting while preserving the rewritten sentence."""
    cleaned = " ".join(text.strip().split())

    for prefix in ("- ", "* ", "• "):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix) :].strip()

    return cleaned.strip('"').strip()


def rewrite_bullet(bullet, job_keywords):
    """
    Rewrite a single resume bullet using Gemini.

    The function returns only the rewritten bullet text and does not create
    routers, frontend changes, LangChain flows, or CrewAI flows.
    """
    if not isinstance(bullet, str) or not bullet.strip():
        raise ValueError("bullet must be a non-empty string.")

    keywords = _normalize_keywords(job_keywords)
    keyword_text = ", ".join(keywords) if keywords else "None provided"

    prompt = f"""
{SYSTEM_PROMPT}

Original bullet:
{bullet.strip()}

Job keywords:
{keyword_text}
""".strip()

    model = _get_model()

    try:
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": 0.3,
            },
        )
    except Exception as exc:
        raise RuntimeError("Gemini API request failed while rewriting bullet.") from exc

    content = getattr(response, "text", None)

    if not content:
        raise RuntimeError("Gemini API returned an empty rewritten bullet.")

    rewritten_bullet = _clean_rewritten_bullet(content)

    if not rewritten_bullet:
        raise RuntimeError("Gemini API returned an invalid rewritten bullet.")

    return rewritten_bullet
