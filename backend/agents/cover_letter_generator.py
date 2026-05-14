import os
from typing import Iterable

from dotenv import load_dotenv
import google.generativeai as genai


SYSTEM_PROMPT = """
You generate tailored professional cover letters for an AI Job Application Assistant.

Rules:
- Write exactly 3 short paragraphs.
- Mention candidate strengths.
- Mention relevant skills naturally.
- Mention 1-2 projects if available.
- Adapt the letter to the role and company.
- Use a professional tone.
- Return only the cover letter text.
- Do not use markdown.
- Do not include explanations.
""".strip()


def _get_model():
    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")

    genai.configure(api_key=api_key)

    return genai.GenerativeModel("gemini-2.5-flash")


def _normalize_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string.")

    return " ".join(value.strip().split())


def _normalize_list(items: Iterable, field_name: str) -> list[str]:
    if items is None:
        return []

    if not isinstance(items, list):
        raise ValueError(f"{field_name} must be a list.")

    normalized = []
    seen = set()

    for item in items:
        cleaned = " ".join(str(item).strip().split())
        key = cleaned.lower()

        if cleaned and key not in seen:
            normalized.append(cleaned)
            seen.add(key)

    return normalized


def _clean_cover_letter(text: str) -> str:
    paragraphs = [
        " ".join(paragraph.strip().split())
        for paragraph in text.strip().splitlines()
        if paragraph.strip()
    ]

    cleaned = "\n\n".join(paragraphs)

    return cleaned.strip('"').strip()


def generate_cover_letter(candidate_name, role, company, skills, projects):
    candidate_name = _normalize_text(candidate_name, "candidate_name")
    role = _normalize_text(role, "role")
    company = _normalize_text(company, "company")

    normalized_skills = _normalize_list(skills, "skills")
    normalized_projects = _normalize_list(projects, "projects")

    skill_text = ", ".join(normalized_skills) if normalized_skills else "None provided"

    project_text = (
        ", ".join(normalized_projects[:2])
        if normalized_projects
        else "None provided"
    )

    prompt = f"""
{SYSTEM_PROMPT}

Candidate name:
{candidate_name}

Role:
{role}

Company:
{company}

Skills:
{skill_text}

Projects:
{project_text}
""".strip()

    model = _get_model()

    try:
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": 0.4,
            },
        )

    except Exception as exc:
        raise RuntimeError(
            "Gemini API request failed while generating cover letter."
        ) from exc

    content = getattr(response, "text", None)

    if not content:
        raise RuntimeError("Gemini API returned an empty cover letter.")

    cover_letter = _clean_cover_letter(content)

    if not cover_letter:
        raise RuntimeError("Gemini API returned an invalid cover letter.")

    return cover_letter