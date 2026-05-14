DEFAULT_MATCH_RESULT = {
    "compatibility_score": 0,
    "matched_skills": [],
    "missing_skills": [],
}


def _get_skill_list(data, key):
    """Safely read a skill list from the expected input dictionary."""
    if not isinstance(data, dict):
        raise ValueError(f"{key} input must be provided inside a dictionary.")

    skills = data.get(key, [])

    if skills is None:
        return []

    if not isinstance(skills, list):
        raise ValueError(f"{key} must be a list.")

    return skills


def _normalize_skills(skills):
    """Convert skills to lowercase strings and remove duplicates."""
    normalized = []
    seen = set()

    for skill in skills:
        if skill is None:
            continue

        cleaned = str(skill).strip().lower()

        if cleaned and cleaned not in seen:
            normalized.append(cleaned)
            seen.add(cleaned)

    return normalized


def calculate_match(resume_data, jd_data):
    """
    Compare resume skills against required JD skills.

    compatibility_score = matched required skills / total required skills * 100
    """
    resume_skills = _normalize_skills(_get_skill_list(resume_data, "skills"))
    required_skills = _normalize_skills(_get_skill_list(jd_data, "required_skills"))

    if not required_skills:
        return DEFAULT_MATCH_RESULT.copy()

    resume_skill_set = set(resume_skills)
    matched_skills = [
        skill for skill in required_skills if skill in resume_skill_set
    ]
    missing_skills = [
        skill for skill in required_skills if skill not in resume_skill_set
    ]

    compatibility_score = round((len(matched_skills) / len(required_skills)) * 100)

    return {
        "compatibility_score": compatibility_score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
    }
