from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from agents.cover_letter_generator import generate_cover_letter

router = APIRouter()


class CoverLetterRequest(BaseModel):
    candidate_name: str = Field(..., min_length=1)
    role: str = Field(..., min_length=1)
    company: str = Field(..., min_length=1)
    skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)


@router.post("/generate-cover-letter")
async def create_cover_letter(payload: CoverLetterRequest):
    try:
        cover_letter = generate_cover_letter(
            payload.candidate_name,
            payload.role,
            payload.company,
            payload.skills,
            payload.projects,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to generate cover letter.",
        ) from exc

    return {
        "cover_letter": cover_letter,
    }