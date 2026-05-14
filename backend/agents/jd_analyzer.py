import json
import os
from typing import Any

from dotenv import load_dotenv
import google.generativeai as genai


DEFAULT_ANALYSIS = {
    "role_title": "",
    "company": "",
    "required_skills": [],
    "preferred_skills": [],
    "experience_level": "",
    "industry": "",
}

SYSTEM_PROMPT = """
You are a job description analyzer for an AI Job Application Assistant.
Extract structured hiring information from raw job description text.

Return ONLY valid JSON with exactly these keys:
{
  "role_title": "",
  "company": "",
  "required_skills": [],
  "preferred_skills": [],
  "experience_level": "",
  "industry": ""
}

Rules:
- Do not include markdown.
- Do not include explanations.
- Use empty strings or empty arrays when information is missing.
- Keep skills concise and technology/tool focused where possible.
- Separate must-have skills into required_skills.
- Put nice-to-have skills into preferred_skills.
""".strip()


def _get_model():
    """Create a Gemini model using GEMINI_API_KEY loaded from .env."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")

    genai.configure(api_key=api_key)
    return genai.GenerativeModel("gemini-2.5-flash")


def _extract_json_object(content: str) -> dict[str, Any]:
    """Parse the model response and recover a JSON object if wrappers appear."""
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        start = content.find("{")
        end = content.rfind("}")

        if start == -1 or end == -1 or start >= end:
            raise ValueError("Gemini response did not contain valid JSON.") from None

        try:
            parsed = json.loads(content[start : end + 1])
        except json.JSONDecodeError as exc:
            raise ValueError("Gemini response JSON could not be parsed.") from exc

    if not isinstance(parsed, dict):
        raise ValueError("Gemini response JSON must be an object.")

    return parsed


def _as_string(value: Any) -> str:
    """Normalize scalar fields into clean strings."""
    if value is None:
        return ""

    if isinstance(value, str):
        return value.strip()

    return str(value).strip()


def _as_string_list(value: Any) -> list[str]:
    """Normalize skill fields into clean, unique string arrays."""
    if value is None:
        return []

    if isinstance(value, str):
        values = [item.strip() for item in value.split(",")]
    elif isinstance(value, list):
        values = [_as_string(item) for item in value]
    else:
        values = [_as_string(value)]

    normalized = []
    seen = set()

    for item in values:
        key = item.lower()

        if item and key not in seen:
            normalized.append(item)
            seen.add(key)

    return normalized


def _normalize_analysis(data: dict[str, Any]) -> dict[str, Any]:
    """Force the analyzer output into the exact contract used by the app."""
    return {
        "role_title": _as_string(data.get("role_title")),
        "company": _as_string(data.get("company")),
        "required_skills": _as_string_list(data.get("required_skills")),
        "preferred_skills": _as_string_list(data.get("preferred_skills")),
        "experience_level": _as_string(data.get("experience_level")),
        "industry": _as_string(data.get("industry")),
    }


def analyze_jd(job_description):
    """
    Analyze a raw job description and return structured JSON.

    This agent uses the Google Gemini API directly. It does not use LangChain,
    CrewAI, or any router/frontend integration.
    """
    if not isinstance(job_description, str) or not job_description.strip():
        raise ValueError("job_description must be a non-empty string.")

    model = _get_model()
    prompt = f"{SYSTEM_PROMPT}\n\nJob description:\n{job_description.strip()}"

    try:
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": 0,
                "response_mime_type": "application/json",
            },
        )
    except Exception as exc:
        print("GEMINI ERROR:", exc)
        raise RuntimeError(f"Gemini API request failed: {str(exc)}") from exc

    content = getattr(response, "text", None)

    if not content:
        raise RuntimeError("Gemini API returned an empty JD analysis response.")

    parsed = _extract_json_object(content)
    normalized = _normalize_analysis(parsed)

    return {**DEFAULT_ANALYSIS, **normalized}
