import json
import os
import re
from typing import Any

from dotenv import load_dotenv
import google.generativeai as genai


DEFAULT_GAP_ANALYSIS = {
    "strengths": [],
    "weaknesses": [],
    "recommendations": [],
}

SYSTEM_PROMPT = """
You generate concise resume improvement recommendations for an AI Job Application Assistant.

Return ONLY valid JSON with exactly this structure:
{
  "recommendations": []
}

Rules:
- Generate maximum 5 recommendations.
- Recommendations must be concise and actionable.
- Avoid duplicate recommendations.
- Do not include markdown.
- Do not include explanations outside JSON.
""".strip()


def _get_model():
    """Create a Gemini model using GEMINI_API_KEY loaded from .env."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")

    genai.configure(api_key=api_key)
    return genai.GenerativeModel("gemini-2.5-flash")


def _require_dict(value: Any, field_name: str) -> dict[str, Any]:
    """Validate dictionary inputs used by the analyzer."""
    if not isinstance(value, dict):
        raise ValueError(f"{field_name} must be a dictionary.")

    return value


def _as_list(value: Any) -> list[Any]:
    """Safely normalize optional list fields."""
    if value is None:
        return []

    if isinstance(value, list):
        return value

    return []


def _as_string_list(value: Any) -> list[str]:
    """Normalize list-like values into clean, unique strings."""
    normalized = []
    seen = set()

    for item in _as_list(value):
        cleaned = " ".join(str(item).strip().split())
        key = cleaned.lower()

        if cleaned and key not in seen:
            normalized.append(cleaned)
            seen.add(key)

    return normalized


def _as_score(value: Any) -> int:
    """Normalize compatibility score into an integer percentage."""
    try:
        score = round(float(value))
    except (TypeError, ValueError):
        return 0

    return max(0, min(100, score))


def _unique_items(items: list[str]) -> list[str]:
    """Remove duplicates while preserving order."""
    unique = []
    seen = set()

    for item in items:
        cleaned = " ".join(str(item).strip().split())
        key = cleaned.lower()

        if cleaned and key not in seen:
            unique.append(cleaned)
            seen.add(key)

    return unique


def _has_quantified_achievements(raw_text: str) -> bool:
    """Check whether resume text contains numbers or percentages."""
    if not isinstance(raw_text, str):
        return False

    return re.search(r"\d+%?|\bpercent\b", raw_text, flags=re.IGNORECASE) is not None


def _build_rule_based_findings(
    resume_data: dict[str, Any],
    jd_data: dict[str, Any],
    match_result: dict[str, Any],
) -> dict[str, list[str]]:
    """Detect strengths and weaknesses before asking Gemini for recommendations."""
    strengths = []
    weaknesses = []

    missing_skills = _as_string_list(match_result.get("missing_skills"))
    matched_skills = _as_string_list(match_result.get("matched_skills"))
    required_skills = _as_string_list(jd_data.get("required_skills"))
    compatibility_score = _as_score(match_result.get("compatibility_score"))

    experience = _as_list(resume_data.get("experience"))
    projects = _as_list(resume_data.get("projects"))
    certifications = _as_list(resume_data.get("certifications"))
    raw_text = str(resume_data.get("raw_text") or "")

    if matched_skills:
        strengths.append(
            f"Resume matches {len(matched_skills)} required skill(s): "
            f"{', '.join(matched_skills[:8])}."
        )

    if compatibility_score >= 60:
        strengths.append(f"Compatibility score is {compatibility_score}%.")
    else:
        weaknesses.append(
            f"Compatibility score is below target at {compatibility_score}%."
        )

    if projects:
        strengths.append("Resume includes project experience.")
    else:
        weaknesses.append("Projects section is missing or empty.")

    if experience:
        strengths.append("Resume includes work or internship experience.")
    else:
        weaknesses.append("Experience section is missing or empty.")

    if certifications:
        strengths.append("Resume includes certifications.")
    else:
        weaknesses.append("Certifications section is missing or empty.")

    if missing_skills:
        weaknesses.append(
            "Missing required skill(s): " + ", ".join(missing_skills[:10]) + "."
        )
    elif required_skills:
        strengths.append("Resume covers all detected required skills.")

    if _has_quantified_achievements(raw_text):
        strengths.append("Resume includes quantified achievements or metrics.")
    else:
        weaknesses.append("Resume lacks quantified achievements or measurable impact.")

    return {
        "strengths": _unique_items(strengths),
        "weaknesses": _unique_items(weaknesses),
    }


def _extract_json_object(content: str) -> dict[str, Any]:
    """Parse Gemini JSON and recover the object if extra text appears."""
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


def _generate_recommendations(
    strengths: list[str],
    weaknesses: list[str],
    resume_data: dict[str, Any],
    jd_data: dict[str, Any],
    match_result: dict[str, Any],
) -> list[str]:
    """Use Gemini only for final concise recommendations."""
    model = _get_model()
    prompt = f"""
{SYSTEM_PROMPT}

Resume strengths:
{json.dumps(strengths, ensure_ascii=False)}

Resume weaknesses:
{json.dumps(weaknesses, ensure_ascii=False)}

JD data:
{json.dumps(jd_data, ensure_ascii=False)}

Match result:
{json.dumps(match_result, ensure_ascii=False)}

Resume context:
{json.dumps({
    "skills": resume_data.get("skills", []),
    "experience": resume_data.get("experience", []),
    "projects": resume_data.get("projects", []),
    "certifications": resume_data.get("certifications", []),
}, ensure_ascii=False)}
""".strip()

    try:
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": 0.2,
                "response_mime_type": "application/json",
            },
        )
    except Exception as exc:
        raise RuntimeError(
            "Gemini API request failed while generating gap recommendations."
        ) from exc

    content = getattr(response, "text", None)

    if not content:
        raise RuntimeError("Gemini API returned empty gap recommendations.")

    parsed = _extract_json_object(content)
    recommendations = _as_string_list(parsed.get("recommendations"))

    return _unique_items(recommendations)[:5]


def analyze_resume_gaps(resume_data, jd_data, match_result):
    """
    Analyze resume gaps with hybrid logic.

    Python rules detect objective strengths and weaknesses first.
    Recommendations are generated locally to avoid Gemini quota issues.
    """
    resume_data = _require_dict(
        resume_data,
        "resume_data"
    )

    jd_data = _require_dict(
        jd_data,
        "jd_data"
    )

    match_result = _require_dict(
        match_result,
        "match_result"
    )

    findings = _build_rule_based_findings(
        resume_data,
        jd_data,
        match_result
    )

    recommendations = []

    missing_skills = match_result.get(
        "missing_skills",
        []
    )

    if missing_skills:
        recommendations.append(
            f"Learn these missing skills: {', '.join(missing_skills[:5])}"
        )

    if not resume_data.get("projects"):
        recommendations.append(
            "Add 2–3 projects relevant to the target role."
        )

    if not resume_data.get("experience"):
        recommendations.append(
            "Add internships or practical experience."
        )

    if not _has_quantified_achievements(
        resume_data.get("raw_text", "")
    ):
        recommendations.append(
            "Add measurable achievements with percentages and numbers."
        )

    recommendations = recommendations[:5]

    return {
        "strengths": findings["strengths"],
        "weaknesses": findings["weaknesses"],
        "recommendations": recommendations,
    }