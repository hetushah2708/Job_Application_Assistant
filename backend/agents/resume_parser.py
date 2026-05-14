from pathlib import Path
import re
from typing import Iterable

import pdfplumber
import spacy


SECTION_HEADERS = {
    "education": {
        "education",
        "academic background",
        "academics",
        "qualification",
        "qualifications",
    },
    "experience": {
        "experience",
        "work experience",
        "professional experience",
        "employment",
        "career history",
    },
    "projects": {
        "projects",
        "project",
        "personal projects",
        "personal project",
        "academic projects",
        "academic project",
        "project experience",
    },
    "certifications": {
        "certifications",
        "certification",
        "certificates",
        "licenses",
        "licenses and certifications",
        "extra curriculars & certification",
        "extra curriculars and certification",
        "extra curriculars & certifications",
        "extra curriculars and certifications",
        "extra-curriculars & certification",
        "extra-curriculars and certification",
    },
    "skills": {
        "skills",
        "technical skills",
        "core skills",
        "technologies",
        "tools",
    },
}

IGNORED_SECTION_HEADERS = {
    "analytical tools",
    "responsibilities",
    "responsibility",
    "tools used",
    "technologies used",
}

SKILL_KEYWORDS = {
    "python",
    "javascript",
    "typescript",
    "java",
    "c++",
    "c#",
    "sql",
    "html",
    "css",
    "react",
    "node.js",
    "fastapi",
    "django",
    "flask",
    "tailwindcss",
    "postgresql",
    "mysql",
    "mongodb",
    "redis",
    "docker",
    "kubernetes",
    "aws",
    "azure",
    "gcp",
    "git",
    "github",
    "linux",
    "machine learning",
    "deep learning",
    "nlp",
    "pandas",
    "numpy",
    "scikit-learn",
    "tensorflow",
    "pytorch",
    "excel",
    "power bi",
    "tableau",
}

EDUCATION_KEYWORDS = {
    "bachelor",
    "master",
    "degree",
    "university",
    "college",
    "school",
    "b.tech",
    "m.tech",
    "b.sc",
    "m.sc",
    "mba",
    "phd",
}

EXPERIENCE_KEYWORDS = {
    "intern",
    "internship",
    "engineer",
    "developer",
    "manager",
    "analyst",
    "consultant",
    "associate",
    "worked",
    "built",
    "developed",
    "managed",
    "led",
}

WORK_ROLE_KEYWORDS = {
    "analyst",
    "associate",
    "consultant",
    "developer",
    "engineer",
    "intern",
    "internship",
    "manager",
}

ACADEMIC_NOISE_KEYWORDS = {
    "academic",
    "bachelor",
    "college",
    "degree",
    "education",
    "gpa",
    "grade",
    "master",
    "school",
    "semester",
    "university",
}

CERTIFICATION_KEYWORDS = {
    "certified",
    "certification",
    "certificate",
    "license",
    "aws certified",
    "microsoft certified",
    "google certified",
}

RESPONSIBILITY_KEYWORDS = {
    "achieved",
    "analyzed",
    "assisted",
    "built",
    "collaborated",
    "created",
    "designed",
    "developed",
    "implemented",
    "improved",
    "led",
    "managed",
    "performed",
    "responsible",
    "worked",
}

PROJECT_TITLE_KEYWORDS = {
    "analysis",
    "analytics",
    "application",
    "app",
    "dashboard",
    "insights",
    "platform",
    "project",
    "system",
    "website",
}

CERTIFICATION_PROVIDERS = {
    "accenture",
    "aws",
    "coursera",
    "google",
    "ibm",
    "jpmorgan",
    "microsoft",
    "tata",
    "udemy",
}

GENERIC_LABELS = {
    "analytical tools",
    "het shah",
    "responsibilities",
    "responsibility",
    "tools",
}

SKILL_DISPLAY_NAMES = {
    "aws": "AWS",
    "azure": "Azure",
    "c#": "C#",
    "c++": "C++",
    "css": "CSS",
    "deep learning": "Deep Learning",
    "django": "Django",
    "docker": "Docker",
    "excel": "Excel",
    "fastapi": "FastAPI",
    "flask": "Flask",
    "gcp": "GCP",
    "git": "Git",
    "github": "GitHub",
    "html": "HTML",
    "java": "Java",
    "javascript": "JavaScript",
    "kubernetes": "Kubernetes",
    "linux": "Linux",
    "machine learning": "Machine Learning",
    "mongodb": "MongoDB",
    "mysql": "MySQL",
    "nlp": "NLP",
    "node.js": "Node.js",
    "numpy": "NumPy",
    "pandas": "Pandas",
    "postgresql": "PostgreSQL",
    "power bi": "Power BI",
    "pytorch": "PyTorch",
    "react": "React",
    "redis": "Redis",
    "scikit-learn": "Scikit-learn",
    "sql": "SQL",
    "tableau": "Tableau",
    "tailwindcss": "TailwindCSS",
    "tensorflow": "TensorFlow",
    "typescript": "TypeScript",
    "python": "Python",
}


def _load_nlp():
    """Load a spaCy pipeline, falling back to a blank English model if needed."""
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        nlp = spacy.blank("en")
        if "sentencizer" not in nlp.pipe_names:
            nlp.add_pipe("sentencizer")
        return nlp


NLP = _load_nlp()


def _extract_pdf_text(file_path: Path) -> str:
    """Read text from every PDF page with pdfplumber."""
    page_texts = []

    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text() or ""
                if text.strip():
                    page_texts.append(text.strip())
    except Exception as exc:
        raise RuntimeError("Unable to extract text from resume PDF.") from exc

    return "\n\n".join(page_texts).strip()


def _normalize_lines(text: str) -> list[str]:
    """Normalize extracted text into unique, useful lines."""
    lines = []
    seen = set()

    for raw_line in text.splitlines():
        line = " ".join(raw_line.strip().split())
        key = line.lower()

        if line and key not in seen:
            lines.append(line)
            seen.add(key)

    return lines


def _is_section_header(line: str) -> str | None:
    normalized = line.strip().lower().rstrip(":")

    if normalized in IGNORED_SECTION_HEADERS:
        return "__ignore__"

    for section, headers in SECTION_HEADERS.items():
        if normalized in headers:
            return section

    return None


def _group_lines_by_section(lines: Iterable[str]) -> dict[str, list[str]]:
    """Collect lines under simple resume section headers."""
    sections = {section: [] for section in SECTION_HEADERS}
    current_section = None

    for line in lines:
        matched_section = _is_section_header(line)

        if matched_section:
            current_section = None if matched_section == "__ignore__" else matched_section
            continue

        if current_section:
            sections[current_section].append(line)

    return sections


def _unique_items(items: Iterable[str]) -> list[str]:
    """Return clean strings while preserving first-seen order."""
    unique = []
    seen = set()

    for item in items:
        cleaned = " ".join(str(item).strip().split())
        key = cleaned.lower()

        if cleaned and key not in seen:
            unique.append(cleaned)
            seen.add(key)

    return unique


def _contains_any(text: str, keywords: Iterable[str]) -> bool:
    lower_text = text.lower()
    return any(keyword in lower_text for keyword in keywords)


def _keyword_in_text(keyword: str, text: str) -> bool:
    """Match skills as standalone terms so 'java' does not match 'javascript'."""
    pattern = rf"(?<![a-zA-Z0-9+#.]){re.escape(keyword)}(?![a-zA-Z0-9+#.])"
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def _strip_list_marker(line: str) -> str:
    """Remove common resume bullet markers and normalize spacing."""
    cleaned = re.sub(r"^\s*[-*•·\u2022]+\s*", "", line)
    cleaned = re.sub(r"^\s*\d+[.)]\s*", "", cleaned)
    return " ".join(cleaned.strip().split())


def _trim_detail_suffix(line: str) -> str:
    """Keep the title portion before a description separator."""
    for separator in (" - ", " – ", " — ", ": "):
        if separator in line:
            return line.split(separator, 1)[0].strip()
    return line.strip()


def _is_long_sentence(line: str, max_words: int = 10) -> bool:
    words = line.split()
    return len(words) > max_words or line.endswith(".")


def _looks_like_responsibility(line: str) -> bool:
    lower_line = line.lower()
    return any(
        re.match(rf"^{re.escape(keyword)}\b", lower_line)
        for keyword in RESPONSIBILITY_KEYWORDS
    )


def _is_generic_label(line: str) -> bool:
    return line.strip().lower().rstrip(":") in GENERIC_LABELS


def _looks_like_project_detail(line: str) -> bool:
    lower_line = line.lower()
    return _looks_like_responsibility(line) or _contains_any(
        lower_line,
        {"tools", "responsibilities", "built", "created", "developed", "using"},
    )


def _looks_like_title(line: str, title_keywords: Iterable[str]) -> bool:
    cleaned = _trim_detail_suffix(_strip_list_marker(line))

    if (
        not cleaned
        or _is_generic_label(cleaned)
        or _is_long_sentence(cleaned)
        or _looks_like_responsibility(cleaned)
    ):
        return False

    if len(cleaned) < 3:
        return False

    # Titles are usually compact noun phrases, not full responsibility bullets.
    return cleaned.istitle() or _contains_any(cleaned, title_keywords)


def _extract_skills(text: str, section_lines: list[str]) -> list[str]:
    skill_matches = []

    for skill in SKILL_KEYWORDS:
        if _keyword_in_text(skill, text):
            skill_matches.append(SKILL_DISPLAY_NAMES.get(skill, skill))

    # Section lines often contain comma-separated skill lists. Only return the
    # matched technology names, never the surrounding sentence or bullet text.
    for line in section_lines:
        parts = line.replace("|", ",").replace(";", ",").split(",")
        for part in parts:
            if _is_long_sentence(part, max_words=6):
                continue

            for skill in SKILL_KEYWORDS:
                if _keyword_in_text(skill, part):
                    skill_matches.append(SKILL_DISPLAY_NAMES.get(skill, skill))

    return _unique_items(skill_matches)


def _extract_education(lines: list[str], section_lines: list[str], doc) -> list[str]:
    education_matches = list(section_lines)
    education_matches.extend(
        line for line in lines if _contains_any(line, EDUCATION_KEYWORDS)
    )

    # ORG entities can help catch university names missed by section parsing.
    education_matches.extend(
        ent.text
        for ent in doc.ents
        if ent.label_ == "ORG" and _contains_any(ent.text, {"university", "college"})
    )

    return _unique_items(education_matches)


def _extract_experience(lines: list[str], section_lines: list[str]) -> list[str]:
    experience_matches = []

    for line in section_lines:
        cleaned = _strip_list_marker(line)

        if (
            cleaned
            and not _is_generic_label(cleaned)
            and not _contains_any(cleaned, ACADEMIC_NOISE_KEYWORDS)
            and not _contains_any(cleaned, PROJECT_TITLE_KEYWORDS)
            and not _looks_like_project_detail(cleaned)
        ):
            experience_matches.append(cleaned)

    for line in lines:
        cleaned = _strip_list_marker(line)

        if (
            _contains_any(cleaned, WORK_ROLE_KEYWORDS)
            and not _contains_any(cleaned, ACADEMIC_NOISE_KEYWORDS)
            and not _contains_any(cleaned, PROJECT_TITLE_KEYWORDS)
            and not _looks_like_project_detail(cleaned)
        ):
            experience_matches.append(cleaned)

    return _unique_items(experience_matches)


def _extract_projects(section_lines: list[str]) -> list[str]:
    project_titles = []

    for line in section_lines:
        title = _trim_detail_suffix(_strip_list_marker(line))

        if (
            _looks_like_title(title, PROJECT_TITLE_KEYWORDS)
            and not _looks_like_project_detail(title)
        ):
            project_titles.append(title)

    return _unique_items(project_titles)


def _extract_certifications(lines: list[str], section_lines: list[str]) -> list[str]:
    certification_matches = []

    for line in section_lines:
        title = _trim_detail_suffix(_strip_list_marker(line))

        if (
            _looks_like_title(title, CERTIFICATION_PROVIDERS | CERTIFICATION_KEYWORDS)
            and not _is_generic_label(title)
        ):
            certification_matches.append(title)

    for line in lines:
        title = _trim_detail_suffix(_strip_list_marker(line))

        if (
            _looks_like_title(title, CERTIFICATION_PROVIDERS | CERTIFICATION_KEYWORDS)
            and not _is_generic_label(title)
        ):
            certification_matches.append(title)

    return _unique_items(certification_matches)


def parse_resume(file_path):
    """
    Parse a resume PDF into simple structured data.

    This v1 parser uses pdfplumber for text extraction, spaCy for NLP/entity
    support, and keyword matching for lightweight section extraction.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Resume file not found: {path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError("Resume parser only supports PDF files.")

    raw_text = _extract_pdf_text(path)
    lines = _normalize_lines(raw_text)
    sections = _group_lines_by_section(lines)
    doc = NLP(raw_text)

    return {
        "raw_text": raw_text,
        "skills": _extract_skills(raw_text, sections["skills"]),
        "education": _extract_education(lines, sections["education"], doc),
        "experience": _extract_experience(lines, sections["experience"]),
        "projects": _extract_projects(sections["projects"]),
        "certifications": _extract_certifications(
            lines,
            sections["certifications"],
        ),
    }
